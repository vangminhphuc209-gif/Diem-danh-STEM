# TỔNG HỢP 10 CÂU HỎI PHỎNG VẤN DỰ KIẾN & HƯỚNG DẪN CHỨNG MINH — DỰ ÁN EDUSAMS

> **Tài liệu đối chiếu:** Mã nguồn thực tế kho `Diem-danh-STEM`, lịch sử Git (`40 commits`), tệp `prep_v2_report.json`, `LIMITATIONS.md` và `CAM_NANG_TOAN_DIEN_THUYET_TRINH_KHKT_2026.md`.  
> **Nguyên tắc trả lời:** Trả lời thẳng trọng tâm, dẫn chứng đúng tệp/dòng mã nguồn, **trung thực khoa học tuyệt đối** với các điểm chưa chứng minh hoặc giới hạn kỹ thuật.  
> **Lưu ý trước giờ thi:** Điền đúng số từ sổ thực nghiệm gốc vào các vị trí đặt trong ngoặc `[...]` ở Câu 5, Câu 6 và Câu 9.

---

## CÂU 1. Điểm mới chính xác của EduSAMS là gì khi YuNet, SFace, MiniFASNetV2 và MobileNetV2 đã có?

**Đối chiếu câu trả lời:** *Nêu phần kế thừa, phần tự làm và so sánh định lượng chứng minh hiệu quả phần tự làm.*

### Trả lời chuẩn phỏng vấn
Dạ thưa Ban Giám khảo, em tách bạch rõ 2 phần:
- **Phần kế thừa (mã nguồn mở / pretrained):** Em sử dụng các mô hình đã huấn luyện sẵn cho bài toán tổng quát gồm `YuNet` (phát hiện mặt), `SFace` (trích đặc trưng 128 chiều), `MiniFASNetV2` (chống giả mạo cơ bản), `YOLOv8n-Pose` (định vị khớp cơ thể) và xương sống `MobileNetV2` (ImageNet).
- **Phần em tự thiết kế và xây dựng gồm 4 điểm chính:**
  1. **Kiến trúc đa luồng bất đồng bộ cho CPU phổ thông** (`ThreadedCamera` + `AsyncFaceWorker` hàng đợi 1 phần tử bỏ khung cũ) trong `edge/face_engine.py`, giúp giao diện luôn hiển thị **25,4 FPS** dù suy luận AI mất **33,9 ms/khung** và chỉ tốn **11,7% CPU**.
  2. **Hậu xử lý định danh chống nhận nhầm:** Kết hợp cân bằng sáng `CLAHE`, khoảng cách an toàn Top-2 thích ứng và bỏ phiếu cửa sổ trượt 3 giây (`>= 6` lượt khớp, tỷ lệ `>= 80%`, điểm TB `>= 0,55`) trong `edge/face_voter.py`, giúp đưa số ca nhận nhầm về **0 ca** trên tập thử nghiệm.
  3. **Chống giả mạo 2 tầng mở rộng cho camera cổng trường:** Trong `edge/anti_spoofing.py`, em bổ sung thuật toán `paper_edge_sides()` (HoughLinesP bắt cạnh thẳng mép giấy/viền ảnh thẻ), phân tích thị sai 3D (`parallax_ratio`) & độ mở mắt (`ear_proxy`), lọc khung mép/góc nghiêng, tự hạ ngưỡng hồng ngoại ban đêm, bình chọn đa khung và tầng dự phòng toán học (FFT Moiré + Laplacian).
  4. **Bài toán đặc thù trường PTDTNT:** Tự thu thập dữ liệu, fine-tune 2 pha và lượng tử hóa `MobileNetV2` nhận diện trang phục dân tộc sáng Thứ Hai từ **27,36 MB xuống 2,76 MB (giảm 89,9%)** (`edge/uniform/uniform_trainer.py`), kết hợp luật đồng phục theo lịch tuần và trạng thái trung gian **`Cần đối soát`** kèm ảnh minh chứng để không trừ điểm oan.
- **So sánh định lượng:** Em đã chứng minh hiệu quả nén mô hình (**-89,9%**), tốc độ hiển thị (**25,4 FPS** so với **33,9 ms** suy luận) và **0 ca nhận nhầm**. Riêng bảng so sánh *ablation* tách từng thành phần hậu xử lý trên cùng một tập video gốc em xin ghi nhận là chưa đo tách riêng đầy đủ để bổ sung ở bước hoàn thiện tiếp theo.

---

## CÂU 2. Mỗi thành viên trực tiếp viết hoặc thử mô-đun nào? Hãy mở mã và giải thích một lỗi từng sửa.

**Đối chiếu câu trả lời:** *Từng em trình bày mã, đầu vào/ra, thay đổi phiên bản và bằng chứng cá nhân.*

### 2.1. Bằng chứng cá nhân theo lịch sử Git (`40 commits`)
- **`mphucdev` (20 commits, 08–09/2026):** Khởi tạo & tái cấu trúc kiến trúc monorepo (`db6c8487`), luồng nhận diện đa người (`ac4abce1`, `f3c2a1bf`), bộ bám sát `tracker.py`, bộ bỏ phiếu `face_voter.py`, chuẩn bị tập dữ liệu & huấn luyện mô hình trang phục dân tộc `uniform_trainer.py`.
- **`ducanhhihih` (4 commits, 08/2026):** Tích hợp chống giả mạo `anti_spoofing.py`, phát hiện người `person_detector.py`, ghi log bất đồng bộ `async_logger.py`, ứng dụng di động Flutter (`mobile/app/`) và xử lý xung đột hợp nhất mã (`460acaec`, `c01e2e4b`).
- **`dongngocquysinho-pixel` / `dongquy` (16 commits, 11–12/2026):** Nâng cấp anti-spoofing 3D (`2a752041`), siết bảo mật Backend (`8c4b32a3`: `security.py`, `rate_limit.py`, `auth.py`, `test_security_hardening.py`), kiểm soát truy cập ảnh & bảo vệ dữ liệu học sinh (`da5756b7`, `75aa7876`: `upload_access.py`, `test_student_data_protection.py`), cấu hình luồng RTSP `go2rtc.yaml` (`d1bc6abb`) và đồng bộ trạm biên `server_bridge.py`.

### 2.2. Các lệnh chứng minh trực tiếp trên PowerShell / VS Code
Mở nhanh VS Code đúng dòng code đã sửa:
```powershell
code C:\Users\FPT\Diem-danh-STEM -g C:\Users\FPT\Diem-danh-STEM\edge\anti_spoofing.py:418 -g C:\Users\FPT\Diem-danh-STEM\backend\app\routers\attendance.py:284
```
Xem bằng chứng tác giả & lịch sử sửa code (không kẹt `(END)`):
```powershell
git -C C:\Users\FPT\Diem-danh-STEM --no-pager shortlog -sn --all
git -C C:\Users\FPT\Diem-danh-STEM --no-pager log --format="%h | %ad | %an | %s" --date=short -n 8 -- backend/app backend/tests edge/
git -C C:\Users\FPT\Diem-danh-STEM --no-pager show 2a752041 -- edge/anti_spoofing.py
git -C C:\Users\FPT\Diem-danh-STEM --no-pager show 8c4b32a3 -- backend/app/routers/attendance.py
```
*(Trên VS Code: mở tab **Explorer** `Ctrl + Shift + E` → mở mục **TIMELINE** ở góc dưới bên trái → bấm vào commit `Dong Quy update` để xem màn hình so sánh 2 cột Đỏ/Xanh.)*

### 2.3. Bằng chứng mã nguồn Trước / Sau & Giải thích chi tiết

#### A. Phía Edge AI — `edge/anti_spoofing.py` (commit `2a752041` → bản hiện tại, dòng 418–526)
- **Đầu vào:** Khung hình BGR (`frame`), hộp tọa độ mặt `(top, right, bottom, left)`, `track_id` từ MOT và 5 điểm mốc khuôn mặt `landmarks` từ YuNet.
- **Đầu ra:** `dict` gồm `is_real`, `live_state` (`LIVE` / `PENDING` / `SPOOF`), `status` (`REAL` / `SPOOF_PHOTO` / `SPOOF_SCREEN`), `confidence`, `details`.
- **Lỗi phiên bản cũ:** Chấm giả mạo đơn khung không có thông tin 3D và không lọc khung mép/nghiêng → ~5% khung người thật bị chấm `p_real < 0,1` gây báo giả mạo nhầm; ảnh phẳng 2D chất lượng cao có lúc lọt qua.
- **Giải thích từng khối code đã sửa:**
  - **Dòng 422–432 (`parallax_ratio`):** Lấy tọa độ 2 mắt và đỉnh mũi từ YuNet, tính tỷ lệ khoảng cách mũi–mắt trái chia mũi–mắt phải `dist_l / (dist_r + 1e-5)`. Mặt thật có chiều sâu 3D nên tỷ lệ thay đổi tự nhiên khi di chuyển; ảnh phẳng 2D bất biến (`p_std < 0,002` ở dòng 488–493).
  - **Dòng 435–444 (`ear_proxy`):** Cắt vùng mắt, dùng bộ lọc `Sobel` dọc/ngang (`std(gy) / std(gx)`) để ước lượng độ mở mắt nhẹ trên CPU.
  - **Dòng 465–481 (`unreliable`, `paper_edge_sides`, `is_ir`):** Loại bỏ khung mặt quá nhỏ (`< LIVE_MIN_FACE_PX`), chạm mép khung hình (`cut_edge`), quay nghiêng quá mạnh (`yaw_bad`) khỏi phép tính trung bình; đếm cạnh thẳng mép giấy bằng `paper_edge_sides()`; tự nhận diện chế độ hồng ngoại ban đêm (`is_ir`) qua độ bão hòa kênh `S`.
  - **Dòng 505–525 (`LIVE_WINDOW`):** Kết luận `SPOOF` chỉ khi đủ `SPOOF_MIN_FRAMES` khung và (`pr_mean <= spoof_mean` + `pr_low >= 0,70`) hoặc thấy mép giấy rõ (`paper_ratio >= 0,60` + `pr_mean < 0,60`).

#### B. Phía Backend — `backend/app/routers/attendance.py` (commit `8c4b32a3`, dòng 284–294)
- **Lỗi phiên bản cũ:** Dùng `base64.b64decode()` thô và lưu thẳng đuôi `.jpg` không kiểm tra kích thước hay chữ ký tệp ảnh.
- **Đã sửa:** Thay bằng `img_bytes, ext = decode_and_validate_image_b64(req.proof_image_base64)` (kiểm tra dung lượng tối đa + magic bytes JPEG/PNG/WEBP hợp lệ trước khi lưu đĩa) và bổ sung bộ test `backend/tests/test_security_hardening.py`.

### 2.4. Kịch bản nói gọn (60–90 giây)
> *"Dạ thưa Ban Giám khảo, toàn bộ quá trình phát triển được lưu vết qua 40 commit trên Git. Em xin mở trực tiếp diff của commit `2a752041` tại `edge/anti_spoofing.py`. Đầu vào là khung hình camera, hộp mặt, `track_id` và 5 điểm mốc từ YuNet; đầu ra là trạng thái `LIVE/PENDING/SPOOF`. Ở bản cũ, học sinh đi sát mép khung hình hoặc quay nghiêng có khoảng 5% khung bị chấm giả mạo nhầm. Em đã sửa bằng cách bổ sung tỷ lệ thị sai 3D mũi–mắt (`parallax_ratio`), độ mở mắt (`ear_proxy`), lọc khung `unreliable` (cắt mép/nghiêng), đếm cạnh mép giấy `paper_edge_sides()` và chốt theo trung bình cửa sổ trượt `LIVE_WINDOW`. Ngoài ra ở Backend (commit `8c4b32a3`), em đã thay giải mã Base64 thô bằng `decode_and_validate_image_b64()` và viết bộ kiểm thử `test_security_hardening.py` để xác nhận ạ."*

---

## CÂU 3. Vì sao có 49/53 lượt đúng ở Bảng 11 nhưng Bảng 12 ghi 46 ảnh kiểm định?

**Đối chiếu câu trả lời:** *Phân biệt hai tập bằng danh sách ID hoặc nhận sai sót, tính lại kết quả.*

### Trả lời chuẩn phỏng vấn
Dạ thưa Ban Giám khảo, đây là **hai tập dữ liệu hoàn toàn khác nhau về bản chất và đơn vị đo**, không phải cùng một tập bị lệch số:
- **46 ảnh kiểm định ở Bảng 12:** Là tập **ảnh tĩnh validation offline** (tỷ lệ 20% tách từ 224 ảnh gốc) dùng để đánh giá mô hình `MobileNetV2` phân loại 2 lớp (`trang_phuc_dan_toc`: **43 ảnh** và `other`: **3 ảnh**), được ghi nhận tự động trong tệp `backend/data/prep_v2_report.json`.
- **49/53 lượt đúng (≈ 92,45%) ở Bảng 11:** Là **53 lượt học sinh đi qua camera thực tế** trong đợt kiểm thử tích hợp kiểm tra đồng phục toàn tuyến (gồm cả đồng phục ngày thường theo màu HSV và trang phục dân tộc).
- Em xin nhận thiếu sót là trong báo cáo chưa chú thích tách bạch rõ đơn vị *“ảnh tĩnh kiểm định”* và *“lượt thử nghiệm thực tế”* ngay dưới hai bảng; em có sẵn tệp `prep_v2_report.json` và danh sách `[53 lượt thực nghiệm gốc]` để đối chiếu ngay ạ.

---

## CÂU 4. Ảnh của cùng người hoặc ảnh tăng cường có nằm cả hai tập huấn luyện và kiểm định không?

**Đối chiếu câu trả lời:** *Chỉ rõ quy tắc chia trước tăng cường; xuất danh sách nhóm và phép thử độc lập.*

### Trả lời chuẩn phỏng vấn
Dạ em xin trả lời trung thực theo đúng mã nguồn tại `edge/tools/step1_data_prep_v2.py` (dòng 276–329):
1. **Về ảnh tăng cường (Augmentation): Tuyệt đối KHÔNG nằm ở cả hai tập.** Ở dòng 280–282, mã nguồn chia **ảnh gốc** thành `train_orig` (80%) và `val_orig` (20%) **trước**, sau đó chỉ áp dụng tăng cường (`augment_light`/`augment_heavy`) trên `train_orig` (dòng 301–319); tập `val_orig` giữ nguyên ảnh gốc, không tăng cường (dòng 322–329 và `val_datagen` trong `uniform_trainer.py` chỉ `rescale=1/255`).
2. **Về ảnh cùng một người: Em xin thẳng thắn thừa nhận có hạn chế.** Hiện mã nguồn dùng `random.shuffle(all_imgs)` theo từng file ảnh chứ chưa gom nhóm theo mã người (`GroupShuffleSplit`), đồng thời tập `val` offline chỉ có 46 ảnh (riêng lớp `other` chỉ có 3 ảnh). Chính trong `edge/uniform/uniform_trainer.py` (dòng 309–320) em cũng đặt cảnh báo không xem điểm val trên tập nhỏ là độ chính xác triển khai thực tế.
- Vì vậy, em chỉ xem kết quả trên 46 ảnh là bước kiểm tra huấn luyện, còn đánh giá thực chất dựa trên **phép thử độc lập trên học sinh thật đi qua cổng** (Bảng 11), và sẽ nâng cấp chia theo nhóm ID người (`GroupKFold`) khi mở rộng dữ liệu.

---

## CÂU 5. 98% chống giả mạo tính từ 49/50 hay 98/100? Ảnh in và màn hình khác nhau ra sao?

**Đối chiếu câu trả lời:** *Có số lượt từng nhóm, bảng nhầm lẫn và tỷ lệ báo nhầm người thật.*

### Trả lời chuẩn phỏng vấn
- **Về mẫu số và phân nhóm:** Tỷ lệ 98% được tính từ `[điền đúng số thực nghiệm gốc: 49/50 hay 98/100]` lượt thử tấn công giả mạo, gồm `[số lượt ảnh in]` lượt ảnh in giấy và `[số lượt màn hình]` lượt màn hình điện thoại/máy tính bảng.
  *(Nếu sổ gốc chưa tách bảng nhầm lẫn hoặc chưa đo tỷ lệ báo nhầm người thật FRR: "Em xin thừa nhận trong báo cáo mới ghi tỷ lệ chặn chung, chưa lập ma trận nhầm lẫn tách riêng ảnh in/màn hình và chưa thống kê đầy đủ tỷ lệ báo nhầm người thật FRR; em xin ghi nhận để bổ sung ngay bảng đối soát chi tiết.")*
- **Khác biệt kỹ thuật trong mã nguồn (`edge/anti_spoofing.py`):**
  - **Ảnh in giấy (`SPOOF_PHOTO`):** Không có vân lưới pixel nhưng có viền mép giấy phẳng, độ bão hòa màu thấp hơn da thật → `MiniFASNetV2` (Class 0, mở rộng khung 2,7 lần) kết hợp hàm `paper_edge_sides()` đếm cạnh thẳng ở `>= 2` phía quanh mặt.
  - **Màn hình điện thoại (`SPOOF_SCREEN`):** Có ánh sáng tự phát, phản xạ bóng kính và vân Moiré lưới pixel → `MiniFASNetV2` (Class 2) kết hợp tầng dự phòng FFT 2D đo đỉnh năng lượng cao tần (`papr_score >= 16,0`) và tỷ lệ lóa sáng (`glare_ratio >= 0,035`).

---

## CÂU 6. 109/110 lượt nhận diện có bao gồm người ngoài danh sách và người đi sát nhau không?

**Đối chiếu câu trả lời:** *Giải thích mẫu thử, tỷ lệ bỏ sót, nhận nhầm và đối soát theo mật độ.*

### Trả lời chuẩn phỏng vấn
- **Về mẫu thử 110 lượt:** Tập mẫu gồm `[ghi rõ số lượt HS trong danh sách / số lượt người ngoài danh sách / số lượt đi nhóm sát nhau từ sổ thực nghiệm gốc]`. Trong đó **1 ca lỗi** là `[bỏ sót không nhận ra (FNIR) hay nhận nhầm]`, và **0 ca nhận nhầm sang học sinh khác**.
  *(Nếu 110 lượt chủ yếu là học sinh đã đăng ký đi lần lượt: "Em xin nói rõ 110 lượt này chủ yếu đo trên học sinh trong danh sách đi qua cổng ở mật độ vừa; phần kiểm thử định lượng riêng theo từng mức mật độ đông và tập người ngoài danh sách quy mô lớn em mới thử nghiệm chức năng, chưa lập bảng đối soát tách riêng và xin bổ sung.")*
- **Cơ chế xử lý trong mã nguồn:**
  - **Người ngoài danh sách:** Phải vượt đồng thời ngưỡng Cosine `0,50`, khoảng cách Top-2 và bộ lọc nhiễu `edge/stranger_filter.py` trước khi kích hoạt cảnh báo `STRANGER`.
  - **Người đi sát nhau:** `MultiObjectTracker` (`edge/tracker.py`, tối đa `MOT_MAX_TRACKS = 8`) bám sát từng người theo `IoU >= 0,25` + khoảng cách tâm `<= 140 px`, mỗi `track_id` có bộ bỏ phiếu `FaceVoter` độc lập để tránh trộn danh tính.

---

## CÂU 7. Đã đo 20 FPS trên i5 thế hệ 8, RAM 8 GB chưa?

**Đối chiếu câu trả lời:** *Trình bản đo đúng cấu hình, hoặc thừa nhận chưa chứng minh.*

### Trả lời chuẩn phỏng vấn
Dạ thưa Ban Giám khảo, **em xin thừa nhận thẳng thắn là em CHƯA đo trực tiếp trên máy Core i5 thế hệ 8, RAM 8 GB ạ.**
- Toàn bộ chỉ số thực nghiệm (**25,4 FPS** hiển thị, **33,9 ms** suy luận mặt, **11,7% CPU** trung bình, đỉnh **23,8%**, RAM **< 2 GB**) được em đo trên máy thực nghiệm **Core i5-12450HX, RAM 16 GB** và em đã công khai sự chênh lệch cấu hình này tại **Bảng 15** của báo cáo.
- Mức ~20 FPS trên i5 thế hệ 8 là **ước lượng suy diễn** dựa trên mức tải dưới 12% CPU, dưới 2 GB RAM và cơ chế tách luồng hiển thị riêng khỏi luồng AI. Em xin ghi nhận đây là nội dung chưa được chứng minh bằng biên bản đo trên đúng phần cứng mục tiêu và sẽ đo thực tế trên máy trường trước khi triển khai rộng.

---

## CÂU 8. Nếu mất mạng qua đêm rồi máy trạm bị tắt trước khi gửi bù, làm sao tránh mất/trùng dữ liệu?

**Đối chiếu câu trả lời:** *Mô tả ID sự kiện, hàng đợi bền vững và kết quả thử khởi động lại.*

### Trả lời chuẩn phỏng vấn
Dạ thưa Thầy/Cô, em giải quyết theo 2 vế tại `edge/server_bridge.py` và `backend/app/routers/attendance.py`:
- **Tránh mất dữ liệu khi mất mạng qua đêm và tắt máy:** Khi gửi HTTP thất bại, `_enqueue_offline()` ghi ngay sự kiện (kèm `timestamp` gốc) vào **hàng đợi bền vững trên ổ đĩa SQLite** (`edge/data/edge_offline_queue.db`, bảng `edge_pending_sync`) và lưu ảnh minh chứng ra đĩa (`edge/data/offline_proofs/`). Khi máy trạm tắt đi bật lại và mạng phục hồi, `_heartbeat_loop()` tự gọi `_flush_offline_queue()` đẩy bù từng đợt 30 bản ghi và **chỉ xóa khỏi SQLite sau khi Backend trả HTTP `200`/`201`**.
- **Tránh trùng dữ liệu — hiện trạng và giới hạn cần thừa nhận:**
  - Hiện tại, payload gửi bù giữ nguyên `timestamp` gốc, còn phía Backend có cơ chế **debounce 3 giây** theo `(student_id, date_only, direction)` (`attendance.py`, dòng 510–551) nên nếu gói tin bị timeout mạng và gửi lại ngay thì chênh lệch `0 giây < 3 giây`, Backend trả `already_checked_in` thay vì chèn trùng.
  - Tuy nhiên, em xin **thừa nhận giới hạn kỹ thuật** ở phiên bản hiện tại: mã nguồn **chưa có trường `event_id` (UUID) với ràng buộc `UNIQUE`** trên bảng `attendance_logs`. Vì debounce chỉ so với bản ghi mới nhất (`ORDER BY id DESC LIMIT 1`), nếu dữ liệu ngoại tuyến cũ được đẩy bù xen kẽ sau dữ liệu mới hơn cùng ngày thì vẫn có rủi ro trùng. Em sẽ bổ sung `event_id` (UUIDv4) + `UNIQUE INDEX` và thực hiện biên bản thử nghiệm ngắt mạng – tắt máy – khởi động lại để đảm bảo chuẩn *idempotency* tuyệt đối.

---

## CÂU 9. Giảm 88,5% thời gian được tính từ bao nhiêu ngày? Có tính thời gian xử lý cảnh báo?

**Đối chiếu câu trả lời:** *Xuất bảng chấm giờ gốc và cách tính trên cùng phạm vi công việc.*

### Trả lời chuẩn phỏng vấn
- Con số giảm **88,5%** được tính từ **480 phút/tuần** (quản lý thủ công) xuống **55 phút/tuần** (dùng EduSAMS): `(480 - 55) / 480 = 88,54%`, dựa trên quá trình theo dõi trong `[điền số ngày/tuần thực tế trong bảng chấm giờ gốc]` tại trường.
- **Về phạm vi công việc (bao gồm xử lý cảnh báo):**
  - `[Nếu 55 phút/tuần ĐÃ cộng thời gian duyệt ảnh "Cần đối soát", xử lý cảnh báo người lạ/giả mạo và khiếu nại → trình bảng chấm giờ gốc tách từng hạng mục phút/tuần.]`
  - `[Nếu CHƯA cộng đủ thời gian xử lý cảnh báo/khiếu nại → thừa nhận thẳng 55 phút mới tính phần điểm danh & tổng hợp sổ, cộng thêm thời gian xử lý cảnh báo và tính lại tỷ lệ giảm thực tế trên cùng phạm vi công việc.]`

---

## CÂU 10. Hồi quy 213 phiếu chứng minh học sinh tự giác hơn hay chỉ có mối liên hệ? Nếu học sinh không đồng thuận thì làm gì?

**Đối chiếu câu trả lời:** *Phân biệt liên hệ với nhân quả; nêu giới hạn và quy trình thay thế không dùng sinh trắc học.*

### Trả lời chuẩn phỏng vấn
1. **Phân biệt mối liên hệ với nhân quả:**
   - Mô hình hồi quy đa biến trên `n = 213` phiếu khảo sát cắt ngang (`R² hiệu chỉnh = 0,676; p < 0,001`) **CHỈ chứng minh mối liên hệ thống kê (association) và mức độ dự báo**, **KHÔNG chứng minh quan hệ nhân quả (causality)** rằng EduSAMS làm học sinh tự giác hơn.
   - **Giới hạn nghiên cứu:** Không có nhóm đối chứng ngẫu nhiên (do đặc thù trường PTDTNT sinh hoạt nội trú đi chung 1 cổng dễ gây hiệu ứng lan tỏa chéo) và dữ liệu thu từ tự báo cáo có thể chịu thiên lệch mong muốn xã hội. Cần kết hợp theo dõi hành vi khách quan theo chiều dọc qua nhiều học kỳ để củng cố.
2. **Quy trình thay thế không dùng sinh trắc học khi học sinh/phụ huynh không đồng thuận:**
   - Tuân thủ **Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15**, hệ thống quản lý đồng thuận 2 lớp tại `backend/app/routers/compliance.py` (bảng `biometric_consent_records`, hỗ trợ rút đồng thuận `REVOKED` và xóa vĩnh viễn véc-tơ khuôn mặt qua `DELETE /compliance/biometric/{student_id}`).
   - Nếu học sinh hoặc phụ huynh **không đồng thuận**, nhà trường **không thu thập ảnh mặt/sinh trắc học**, **không trừ điểm hay phân biệt đối xử**, và học sinh được điểm danh bình thường bằng 1 trong 2 phương thức không sinh trắc học đã tích hợp sẵn (`backend/app/routers/attendance.py`, dòng 40):
     1. **Quét thẻ mã QR cá nhân (`QR_SCAN`)** tại cổng trường (tạo thẻ từ `edge/tools/generate_qr.py`).
     2. **Điểm danh thủ công (`MANUAL`)** do GVCN hoặc giám thị ghi nhận trên Web Dashboard.
