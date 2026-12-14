"""
app/services/assistant_docs.py — Kho tài liệu cho trợ lý AI, đọc tự động từ thư mục.

Cấu trúc thư mục (mặc định backend/data/assistant_docs, đổi bằng biến môi trường ASSISTANT_DOCS_DIR):

    assistant_docs/
      chung/          ← tài liệu dùng cho MỌI trường (hướng dẫn sử dụng nền tảng...)
      truong_10/      ← tài liệu RIÊNG của trường có id = 10 (nội quy, giới thiệu, sổ tay...)
      truong_11/      ← ...

Chỉ cần chép file .docx / .pdf / .md / .txt vào đúng thư mục, trợ lý tự đọc lại khi file thay đổi
(không cần khởi động lại máy chủ).

Quyền: tài liệu trong truong_<id> chỉ dùng để trả lời thành viên ĐÃ ĐƯỢC DUYỆT của trường đó
(assistant_service chỉ gọi search(school_id=...) sau khi đã kiểm tra thành viên).
Người chưa có trường chỉ được tìm trong "chung".

LƯU Ý: không đặt tài liệu có thông tin cá nhân (danh sách học sinh, số điện thoại...) vào đây.
"""
from __future__ import annotations

import logging
import os
import re
import threading
import unicodedata
import zipfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from xml.etree import ElementTree as ET

from app.config import BASE_DIR

log = logging.getLogger("stem.assistant.docs")

SUPPORTED = {".docx", ".pdf", ".md", ".txt"}
CHUNK_CHARS = 900
MAX_FILE_BYTES = 15 * 1024 * 1024
W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"

STOPWORDS = set("""
và là của có cho các những được một trong khi thì này đó với không để từ ra vào lên như nào gì
em tôi mình bạn ạ nhé ơi vậy thế sao làm hãy xin muốn cần phải bị đã đang sẽ rồi nữa hay hoặc
""".split())

_lock = threading.Lock()
_cache: Dict[str, Tuple[float, List[Dict]]] = {}   # đường dẫn file → (mtime, các đoạn)


def docs_root() -> Path:
    return Path(os.getenv("ASSISTANT_DOCS_DIR") or (BASE_DIR / "data" / "assistant_docs"))


def _norm(s: str) -> str:
    return unicodedata.normalize("NFC", (s or "").lower())


def _tokens(s: str) -> List[str]:
    return [t for t in re.findall(r"\w+", _norm(s)) if t not in STOPWORDS and not t.isdigit()]


def _bigrams(tokens: List[str]) -> set:
    return {f"{a} {b}" for a, b in zip(tokens, tokens[1:])}


# ─── Đọc file ────────────────────────────────────────────────────────────────
def _docx_blocks(path: Path) -> List[str]:
    """Đoạn văn và từng dòng bảng (các ô nối bằng ' | '), giữ đúng thứ tự trong tài liệu."""
    from app.services.rule_parser_service import validate_safe_docx_zip
    raw_bytes = path.read_bytes()
    validate_safe_docx_zip(raw_bytes)
    with zipfile.ZipFile(path) as zf:
        xml_bytes = zf.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    body = root.find(f"{W}body")
    out: List[str] = []

    def text_of(el) -> str:
        return "".join(t.text or "" for t in el.iter(f"{W}t")).strip()

    for el in list(body) if body is not None else []:
        if el.tag == f"{W}p":
            t = text_of(el)
            if t:
                out.append(t)
        elif el.tag == f"{W}tbl":
            for tr in el.iter(f"{W}tr"):
                cells = []
                for tc in tr.findall(f"{W}tc"):
                    parts = [text_of(p) for p in tc.iter(f"{W}p")]
                    c = " ".join(p for p in parts if p)
                    if c:
                        cells.append(c)
                if cells:
                    out.append(" | ".join(cells))
    return out


def _pdf_blocks(path: Path) -> List[str]:
    from pypdf import PdfReader
    out = []
    for page in PdfReader(str(path)).pages:
        for line in (page.extract_text() or "").split("\n"):
            if line.strip():
                out.append(line.strip())
    return out


def _text_blocks(path: Path) -> List[str]:
    raw = path.read_text(encoding="utf-8", errors="ignore")
    return [p.strip() for p in re.split(r"\n\s*\n|\n(?=#)", raw) if p.strip()]


def _is_heading(t: str) -> bool:
    return bool(re.match(r"^(#+ |\[|PHẦN|Phần|Mục|MỤC|Chương|CHƯƠNG|Điều|ĐIỀU|[IVX]+\.|\d+\.\s)", t)) or \
        (len(t) < 90 and t.upper() == t and any(c.isalpha() for c in t))


def _chunk(blocks: List[str], title: str) -> List[Dict]:
    """Gom các đoạn thành phần ~CHUNK_CHARS ký tự, ngắt ở tiêu đề. Mỗi dòng bảng dài đứng riêng."""
    chunks, cur, heading = [], [], ""

    def flush():
        if cur:
            text = "\n".join(cur)
            chunks.append({"title": title, "heading": heading, "text": text})

    for b in blocks:
        if _is_heading(b) and len(b) < 160:
            flush(); cur = []
            heading = b.lstrip("# ").strip()
            cur.append(b)
            continue
        if " | " in b and len(b) > 300:          # một dòng bảng dài = một phần
            flush(); cur = []
            chunks.append({"title": title, "heading": heading, "text": b[:CHUNK_CHARS * 3]})
            continue
        if sum(len(x) for x in cur) + len(b) > CHUNK_CHARS and cur:
            flush(); cur = [heading] if heading else []
        cur.append(b)
    flush()
    for c in chunks:
        toks = _tokens(c["heading"] + " " + c["text"])
        c["tokens"] = set(toks)
        c["bigrams"] = _bigrams(toks)
    return chunks


def _load_file(path: Path) -> List[Dict]:
    try:
        st = path.stat()
        if st.st_size > MAX_FILE_BYTES:
            log.warning(f"[ASSISTANT_DOCS] Bỏ qua {path.name}: file quá lớn.")
            return []
        key = str(path)
        with _lock:
            hit = _cache.get(key)
            if hit and hit[0] == st.st_mtime:
                return hit[1]
        ext = path.suffix.lower()
        blocks = _docx_blocks(path) if ext == ".docx" else _pdf_blocks(path) if ext == ".pdf" else _text_blocks(path)
        chunks = _chunk(blocks, path.stem.replace("_", " "))
        with _lock:
            _cache[key] = (st.st_mtime, chunks)
        log.info(f"[ASSISTANT_DOCS] Đã đọc {path.name}: {len(chunks)} phần.")
        return chunks
    except Exception as e:
        log.warning(f"[ASSISTANT_DOCS] Không đọc được {path.name}: {e}")
        return []


def _folders(school_id: Optional[int]) -> List[Path]:
    root = docs_root()
    out = [root / "chung"]
    if school_id:
        out.append(root / f"truong_{int(school_id)}")
    return out


def list_documents(school_id: Optional[int]) -> List[Dict]:
    docs = []
    for folder in _folders(school_id):
        if not folder.is_dir():
            continue
        for p in sorted(folder.iterdir()):
            if p.is_file() and p.suffix.lower() in SUPPORTED and not p.name.startswith(("~$", ".", "_")):
                docs.append({"file": p.name, "scope": "chung" if folder.name == "chung" else "truong",
                             "chunks": len(_load_file(p))})
    return docs


def search(school_id: Optional[int], question: str, k: int = 3) -> List[Dict]:
    """Tìm các phần tài liệu liên quan nhất. Điểm = số từ trùng + 3 × số cụm 2 từ trùng.
    school_id=None → chỉ tìm trong 'chung'."""
    q_tokens = _tokens(question)
    if not q_tokens:
        return []
    q_set, q_bi = set(q_tokens), _bigrams(q_tokens)
    scored = []
    for folder in _folders(school_id):
        if not folder.is_dir():
            continue
        for p in folder.iterdir():
            if not (p.is_file() and p.suffix.lower() in SUPPORTED) or p.name.startswith(("~$", ".", "_")):
                continue
            for c in _load_file(p):
                bi = len(q_bi & c["bigrams"])
                score = len(q_set & c["tokens"]) + 3 * bi
                if bi >= 1 and score >= 5:
                    scored.append((score, bi, c))
    scored.sort(key=lambda x: (-x[0], -x[1]))
    return [{"title": c["title"], "heading": c["heading"], "text": c["text"], "score": s, "bigrams": bi}
            for s, bi, c in scored[:k]]


def format_for_prompt(chunks: List[Dict]) -> str:
    return "\n\n".join(f"[Tài liệu: {c['title']}{' — ' + c['heading'] if c['heading'] else ''}]\n{c['text']}"
                       for c in chunks)
