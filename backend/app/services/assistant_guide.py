"""
app/services/assistant_guide.py — Hướng dẫn sử dụng trang web EduSAMS cho trợ lý AI.

Mỗi mục: tiêu đề, vai trò được xem, từ khoá (cho chế độ không có AI) và nội dung.
Tên nút / tên mục viết ĐÚNG như trên giao diện (trang chủ React + trang Dashboard /app).
Khi đổi giao diện, cập nhật file này để trợ lý hướng dẫn đúng.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Dict, List

BGH = {"HEADMASTER", "VICE_PRINCIPAL", "ADMIN", "PLATFORM_ADMIN"}
STAFF = {"TEACHER", "INSPECTOR"} | BGH
ALL = {"STUDENT", "PARENT"} | STAFF

GUIDE: List[Dict] = [
    {
        "id": "overview",
        "title": "Tổng quan trang web",
        "roles": ALL,
        "keywords": ["tổng quan", "trang web", "giới thiệu web", "có gì", "dùng thế nào", "sử dụng", "hướng dẫn", "chức năng", "ứng dụng"],
        "text": (
            "Trang web có 2 khu vực:\n"
            "- Trang chủ (bảng tin trường): có thanh tab ngay dưới đầu trang, mỗi vai trò thấy các tab khác nhau.\n"
            "- Trang Dashboard: bấm nút \"Dashboard\" ở góc trên bên phải. Menu chức năng nằm ở cột bên trái "
            "(trên điện thoại bấm biểu tượng menu để mở). Giáo viên, Giám thị, Ban giám hiệu sau khi đăng nhập "
            "được chuyển thẳng vào Dashboard.\n"
            "- Nút \"Hỏi trợ lý AI\" ở góc phải dưới có ở cả hai khu vực.\n"
            "- Nút mặt trời/mặt trăng trên đầu trang để đổi giao diện sáng/tối."
        ),
    },
    {
        "id": "login",
        "title": "Đăng nhập",
        "roles": ALL,
        "keywords": ["đăng nhập", "login", "vào web", "không vào được", "tên đăng nhập"],
        "text": (
            "1. Mở trình duyệt (Chrome hoặc Safari), vào trang web EduSAMS của trường, bấm \"Đăng Nhập\" ở góc trên bên phải.\n"
            "2. Nhập tên đăng nhập HOẶC số điện thoại, và mật khẩu (học sinh dùng tài khoản GVCN cấp; bấm biểu tượng con mắt để xem lại mật khẩu).\n"
            "3. Ở dòng \"Tôi sẵn sàng chia sẻ thông tin của mình\" bấm chọn \"Đồng ý\" (bắt buộc), rồi bấm \"Đăng Nhập\".\n"
            "- Sau lần đầu đăng nhập nên đổi mật khẩu: bấm ảnh đại diện góc trên phải → \"Đổi Mật Khẩu\".\n"
            "- Trên điện thoại, vào Dashboard bằng cách bấm ảnh đại diện góc trên phải → \"Vào Bảng Quản Trị\".\n"
            "- Học sinh đăng nhập lần đầu phải chờ GVCN hoặc Ban giám hiệu duyệt (thấy thông báo \"Đang chờ duyệt\").\n"
            "- Tài khoản mới đăng ký phải gửi yêu cầu tham gia trường và được duyệt mới dùng được đầy đủ."
        ),
    },
    {
        "id": "register",
        "title": "Đăng ký tài khoản và tham gia trường",
        "roles": ALL,
        "keywords": ["đăng ký", "tạo tài khoản", "tham gia trường", "gia nhập", "mã mời", "chọn trường", "tìm trường"],
        "text": (
            "1. Bấm \"Đăng Ký\" → chọn vai trò (Học Sinh, Giáo Viên, Phụ Huynh, Giám Thị) → điền họ tên, tên đăng nhập, "
            "số điện thoại, mật khẩu (tối thiểu 6 ký tự).\n"
            "2. Sau đó cửa sổ \"Tìm & Chọn Trường Học\" mở ra: gõ tên trường hoặc tỉnh → bấm \"Chọn\" → \"Gửi yêu cầu tham gia trường\".\n"
            "3. Chờ nhà trường duyệt ở mục \"Duyệt Gia Nhập\".\n"
            "- Giáo viên, Giám thị, Ban giám hiệu cần MÃ MỜI do Hiệu trưởng cung cấp để được nhận đúng vai trò."
        ),
    },
    {
        "id": "password",
        "title": "Quên mật khẩu / đổi mật khẩu",
        "roles": ALL,
        "keywords": ["quên mật khẩu", "mật khẩu", "đổi mật khẩu", "otp", "lấy lại"],
        "text": (
            "- Quên mật khẩu: trong cửa sổ Đăng nhập bấm \"Quên mật khẩu?\" → nhập số điện thoại đã đăng ký → nhập mã OTP "
            "gửi về điện thoại (hiệu lực 5 phút) → đặt mật khẩu mới.\n"
            "- Đổi mật khẩu khi đã đăng nhập: bấm vào tên của bạn ở góc trên bên phải → \"Đổi Mật Khẩu\".\n"
            "- Không nhận được OTP: liên hệ GVCN hoặc Ban giám hiệu để được đặt lại mật khẩu (mục \"Quản Lý Nhân Sự\")."
        ),
    },
    # ── PHỤ HUYNH ─────────────────────────────────────────────────────────
    {
        "id": "parent_link",
        "title": "Phụ huynh liên kết với con",
        "roles": {"PARENT", "STUDENT"} | BGH,
        "keywords": ["liên kết", "thêm con", "kết nối con", "mã mời phụ huynh", "mã ph", "xác minh con", "chưa thấy con"],
        "text": (
            "Cách nhanh nhất (1 chạm):\n"
            "1. Học sinh vào Dashboard → menu \"Tài Khoản\" → khung \"Mã Mời Phụ Huynh\" có mã dạng PH-XXXXXX và mã QR.\n"
            "2. Phụ huynh vào Dashboard → \"Tài Khoản\" → \"+ Liên Kết Con\" (hoặc \"Lịch Sử Điểm Danh\" → \"+ 🔗 Thêm Con\") "
            "→ nhập mã PH-... hoặc quét mã QR. Liên kết bằng mã mời được xác minh ngay.\n"
            "Cách thủ công: nhập Mã học sinh kèm ngày sinh của con hoặc số điện thoại phụ huynh đã đăng ký với trường. "
            "Nếu thông tin không khớp, liên kết chờ nhà trường xác minh — trong thời gian đó chưa xem được dữ liệu của con."
        ),
    },
    {
        "id": "parent_attendance",
        "title": "Phụ huynh xem điểm danh và nề nếp của con",
        "roles": {"PARENT"} | BGH,
        "keywords": ["xem điểm danh", "điểm danh của con", "con đi học", "lịch sử", "nề nếp của con", "vi phạm của con"],
        "text": (
            "- Trang chủ → tab \"Điểm Danh Của Con\": dòng thời gian giờ vào/ra, đúng giờ hay trễ, đồng phục.\n"
            "- Trang chủ → tab \"Nề Nếp Của Con\": số lần trễ, vắng, sai đồng phục, biểu đồ theo tuần, và nút \"Nhờ AI giải thích\".\n"
            "- Dashboard → \"Lịch Sử Điểm Danh\": bảng chi tiết từng lượt, có cột Điểm Trừ và Khiếu Nại.\n"
            "- Có nhiều con: chọn con ở ô chọn phía trên.\n"
            "- Bạn cũng có thể hỏi trực tiếp trợ lý: \"Hôm nay con tôi đi học lúc mấy giờ?\""
        ),
    },
    {
        "id": "leave",
        "title": "Xin nghỉ phép",
        "roles": {"PARENT", "STUDENT"} | STAFF,
        "keywords": ["xin nghỉ", "nghỉ phép", "đơn nghỉ", "nghỉ học", "ốm", "xin phép"],
        "text": (
            "Phụ huynh / học sinh:\n"
            "- Trang chủ → tab \"Điểm Danh Của Con\" → nút \"Nộp Đơn Xin Nghỉ Cho Con\" ở cuối trang (phụ huynh), HOẶC\n"
            "- Dashboard → \"Đơn Nghỉ Phép\" → \"+ Tạo Đơn Xin Phép\" → chọn từ ngày, đến ngày, ghi lý do → gửi.\n"
            "Đơn gửi tới GVCN, trạng thái hiện Chờ duyệt / Đã duyệt / Từ chối. Ngày nghỉ có đơn được duyệt tính là "
            "\"nghỉ có phép\", không bị trừ điểm vắng.\n"
            "Giáo viên / BGH: Dashboard → \"Đơn Nghỉ Phép\" → lọc \"Chờ Duyệt\" → bấm duyệt hoặc từ chối ở cột Thao Tác "
            "(GVCN cũng thấy đơn chờ duyệt ngay trong \"Lớp Chủ Nhiệm\")."
        ),
    },
    {
        "id": "dispute",
        "title": "Khiếu nại kết quả điểm danh / nề nếp",
        "roles": ALL,
        "keywords": ["khiếu nại", "sai", "ghi nhầm", "nhận diện sai", "không đúng", "phản hồi", "oan"],
        "text": (
            "Khi camera ghi nhầm (ví dụ báo trễ hoặc sai đồng phục nhưng thực tế không phải):\n"
            "- Học sinh / phụ huynh: Dashboard → \"Khiếu Nại Nề Nếp\" → \"+ Gửi Khiếu Nại Mới\", hoặc ở \"Lịch Sử Điểm Danh\" "
            "bấm khiếu nại ngay tại dòng bị ghi sai. Ghi rõ lý do, có thể kèm ảnh minh chứng.\n"
            "- Quy trình 2 cấp: Cấp 1 GVCN xử lý; nếu chưa giải quyết được, GVCN chuyển lên Cấp 2 (Giám thị). "
            "Kết quả và ghi chú hiện ở cột \"Ghi Chú Giải Quyết\".\n"
            "- Cán bộ: Dashboard → \"Khiếu Nại\" → lọc theo trạng thái (Chờ Xử Lý, Đã Chấp Nhận, Đã Từ Chối, Đã Leo Thang)."
        ),
    },
    # ── HỌC SINH ──────────────────────────────────────────────────────────
    {
        "id": "student_home",
        "title": "Học sinh: các mục dành cho bạn",
        "roles": {"STUDENT"} | BGH,
        "keywords": ["học sinh", "của tôi", "của em", "mã qr", "tham gia lớp", "vào lớp", "bảng vinh danh", "chuỗi", "lớp học", "thảo luận", "điểm danh của tôi"],
        "text": (
            "Trang chủ:\n"
            "- \"Bảng Tin Trường\": thông báo của nhà trường.\n"
            "- \"Lớp Học & Thảo Luận\": trao đổi trong lớp.\n"
            "- \"Bảng Vinh Danh\": chuỗi ngày đúng giờ (chuỗi lửa) và bảng xếp hạng.\n"
            "- \"Nề Nếp Của Tôi\": thống kê trễ/vắng/đồng phục và nút \"Nhờ AI gợi ý\".\n"
            "- \"Điểm Danh Của Tôi\": thẻ mã QR điểm danh và lịch sử gần đây.\n"
            "Dashboard: \"Cập Nhật Khuôn Mặt\", \"Lịch Sử Điểm Danh\", \"Đơn Nghỉ Phép\", \"Khiếu Nại Nề Nếp\", \"Tài Khoản\" "
            "(mã mời phụ huynh, lớp học của em, nút \"📷 Tham Gia Lớp\")."
        ),
    },
    {
        "id": "face",
        "title": "Quét khuôn mặt / cập nhật FaceID",
        "roles": {"STUDENT", "TEACHER"} | BGH,
        "keywords": ["khuôn mặt", "faceid", "face id", "quét mặt", "quét khuôn mặt", "chụp mặt", "chụp ảnh",
                     "ảnh nhận diện", "đăng ký khuôn mặt", "nhận diện không được", "camera không nhận", "cập nhật mặt"],
        "text": (
            "Học sinh tự cập nhật: Dashboard (trên điện thoại: ảnh đại diện → \"Vào Bảng Quản Trị\") → menu bên trái "
            "(điện thoại bấm ☰) → \"Cập Nhật Khuôn Mặt\". Có 2 cách:\n"
            "Cách 1 — Quét 3D qua camera (khuyên dùng, nhận diện chuẩn nhất, khoảng 13 giây):\n"
            "  1. Chọn tab \"🎥 Quét 3D Qua Camera\" → bấm \"🎥 Mở Camera Quét Trực Tiếp →\".\n"
            "  2. Đọc \"Cam Kết Bảo Vệ Dữ Liệu Sinh Trắc Học\", tích ô đồng ý rồi tiếp tục; bấm \"Cho phép\" khi trình duyệt hỏi quyền camera.\n"
            "  3. Giữ mặt trong khung tròn, làm chậm rãi theo 5 bước: nhìn thẳng → quay sang TRÁI → quay sang PHẢI → "
            "hơi ngước cằm lên → hơi cúi nhẹ xuống. Hệ thống tự chụp khi đủ góc, không cần bấm nút.\n"
            "  4. Chờ thông báo thành công là xong.\n"
            "Cách 2 — Tải ảnh có sẵn (khi không có camera): tab \"📁 Tải Ảnh Từ Thiết Bị\" → chọn ảnh chân dung rõ mặt → "
            "bấm \"🚀 Cập Nhật Ảnh Này\".\n"
            "Mẹo để camera cổng trường nhận diện đúng: chỗ đủ sáng, không ngược sáng, nhìn thẳng, không đeo khẩu trang, "
            "kính râm, không đội mũ che trán.\n"
            "Nếu mở trang trong Zalo/Facebook mà camera không bật: bấm dấu 3 chấm ⋮ → \"Mở bằng trình duyệt\" (Chrome/Safari).\n"
            "GVCN quét giúp học sinh: Dashboard → \"Học Sinh\" → \"📸 Cấp Mã & Quét FaceID\" → làm 4 bước (nhìn thẳng, "
            "nghiêng trái, nghiêng phải, ngước cằm/mỉm cười), mỗi bước bấm \"📸 Chụp Góc Này\" (hoặc phím Space), xong bấm "
            "\"🎉 Hoàn Tất & Cấp Thẻ QR\". Xem/duyệt ảnh ở \"Duyệt Xác Minh\".\n"
            "Cần hỗ trợ (quên mật khẩu, chưa được duyệt, không mở được camera): liên hệ giáo viên chủ nhiệm.\n"
            "Dữ liệu khuôn mặt chỉ dùng để điểm danh và chỉ thu thập khi có sự đồng ý của phụ huynh (Nghị định 13/2023)."
        ),
    },
    {
        "id": "feed_notify",
        "title": "Bảng tin, thông báo và lời nhắn",
        "roles": ALL,
        "keywords": ["bảng tin", "bản tin", "thông báo", "chuông", "lời nhắn", "tin nhắn", "sự kiện", "bài đăng", "đăng bài", "bình luận"],
        "text": (
            "- Trang chủ → tab \"Bảng Tin Trường\" (phụ huynh: \"Bản Tin & Sự Kiện\"): thông báo, sự kiện của nhà trường.\n"
            "- Biểu tượng chuông 🔔 trên đầu trang: thông báo mới dành cho bạn (đi trễ, vắng, đơn nghỉ được duyệt...). Bấm vào để xem.\n"
            "- Phụ huynh: tab \"Lời Nhắn GVCN\" để đọc lời nhắn của giáo viên chủ nhiệm.\n"
            "- Giáo viên: tab \"Thông Báo Lớp\" để gửi thông báo cho lớp; tab \"Duyệt Thảo Luận\" để duyệt bài trong lớp học.\n"
            "- Ban giám hiệu: tab \"Ghim Thông Báo Toàn Trường\" để ghim thông báo lên đầu bảng tin."
        ),
    },
    {
        "id": "trends_self",
        "title": "Xem nề nếp, xu hướng và nhận gợi ý cải thiện",
        "roles": ALL,
        "keywords": ["nề nếp của tôi", "nề nếp của con", "xu hướng", "biểu đồ", "nhờ ai", "phân tích", "điểm nề nếp", "tiến bộ"],
        "text": (
            "- Học sinh: Trang chủ → tab \"Nề Nếp Của Tôi\". Phụ huynh: tab \"Nề Nếp Của Con\". Giáo viên, BGH: tab \"Phân Tích Xu Hướng\".\n"
            "- Màn hình cho thấy số ngày trễ, vắng, sai đồng phục, biểu đồ theo tuần và theo thứ, xu hướng tăng/giảm.\n"
            "- Bấm nút AI trên màn hình đó để nhận nhận xét và gợi ý cải thiện.\n"
            "- Hoặc hỏi trực tiếp trợ lý, ví dụ: \"Tôi hay đi học muộn, có giải pháp nào không?\"\n"
            "- Quyền xem: học sinh chỉ xem của mình, phụ huynh chỉ xem con đã xác minh, GVCN chỉ xem học sinh lớp chủ nhiệm."
        ),
    },
    {
        "id": "assistant_help",
        "title": "Dùng trợ lý AI",
        "roles": ALL,
        "keywords": ["trợ lý", "chatbot", "hỏi ai", "hỏi gì", "bảo mật", "riêng tư", "ai biết"],
        "text": (
            "- Bấm nút tròn \"Hỏi trợ lý AI\" ở góc phải dưới màn hình (có ở cả Trang chủ và Dashboard).\n"
            "- Hỏi được: cách dùng từng chức năng, nội quy, giờ giấc, giới thiệu trường của bạn, giải pháp để không đi muộn/vi phạm.\n"
            "- Dữ liệu điểm danh: học sinh hỏi về chính mình; phụ huynh hỏi về con đã được xác minh; GVCN hỏi về học sinh lớp "
            "chủ nhiệm (gõ họ tên đầy đủ hoặc mã học sinh). Người khác không xem được.\n"
            "- Nút thùng rác trên đầu khung chat để xoá cuộc trò chuyện. Câu trả lời tự động có thể chưa chính xác."
        ),
    },
    # ── GIÁO VIÊN ─────────────────────────────────────────────────────────
    {
        "id": "teacher_homeroom",
        "title": "GVCN: quản lý lớp chủ nhiệm",
        "roles": {"TEACHER"} | BGH,
        "keywords": ["lớp chủ nhiệm", "gvcn", "sĩ số", "báo phụ huynh", "mã mời lớp", "in qr", "giáo viên"],
        "text": (
            "Dashboard → \"Lớp Chủ Nhiệm\":\n"
            "- Sĩ số hôm nay: đúng giờ, đi trễ, có phép, vắng chưa phép, lỗi nề nếp.\n"
            "- \"🎟️ Mã mời\" và \"📱 Mã QR & In A4\": để học sinh tham gia lớp.\n"
            "- \"📢 1-Chạm Báo Phụ Huynh Vắng\": báo cho phụ huynh các em vắng.\n"
            "- Danh sách \"Đơn Phép Chờ Duyệt\" và \"Khiếu Nại Cấp 1\" của lớp để xử lý nhanh.\n"
            "Ngoài ra: \"Học Sinh\" (tìm, thêm học sinh thủ công), \"Duyệt Xác Minh\" (duyệt ảnh khuôn mặt/giấy tờ)."
        ),
    },
    {
        "id": "staff_attendance",
        "title": "Cán bộ: sổ điểm danh",
        "roles": STAFF,
        "keywords": ["sổ điểm danh", "chốt vắng", "xuất báo cáo", "người lạ", "lượt ra về", "đối chiếu", "báo cáo"],
        "text": (
            "Dashboard → \"Điểm Danh\":\n"
            "- Chọn ngày (Hôm Nay / Hôm Qua) và lớp; các tab: Toàn Bộ Lượt Điểm Danh, Lượt Đến Trường, Lượt Ra Về, "
            "Bảng Đối Chiếu Hiện Diện, Cảnh Báo Người Lạ.\n"
            "- \"⚡ Chốt Vắng Hôm Nay\": ghi vắng cho học sinh chưa điểm danh (em có đơn phép được tính có phép).\n"
            "- \"📄 Xuất Báo Cáo\" để tải báo cáo; Màn Hình Chính có \"Xuất Báo Cáo (PDF/Word)\".\n"
            "- Cột \"Minh Chứng\" có ảnh camera chụp lúc điểm danh."
        ),
    },
    {
        "id": "staff_violations",
        "title": "Sổ vi phạm & nề nếp, phân tích xu hướng",
        "roles": STAFF,
        "keywords": ["vi phạm", "biên bản", "trừ điểm", "hoàn điểm", "sổ vi phạm", "đoàn trường", "xu hướng", "vi phạm nhiều lần"],
        "text": (
            "- Dashboard → \"Sổ Vi Phạm & Nề Nếp\": xem học sinh vi phạm trong ngày; \"➕ Lập Biên Bản Vi Phạm Trực Tiếp\" "
            "(chọn học sinh/lớp, tiêu chí, số điểm trừ, mô tả, minh chứng); \"🖨️ In Báo Cáo Đoàn Trường\"; "
            "báo cáo theo từng lớp.\n"
            "- Trang chủ → tab \"Phân Tích Xu Hướng\": danh sách học sinh vi phạm nhiều lần, biểu đồ theo tuần/thứ, "
            "và nút \"Phân tích bằng AI\" để nhận gợi ý cách hỗ trợ + tin nhắn nháp gửi phụ huynh."
        ),
    },
    {
        "id": "emulation",
        "title": "Điểm thi đua các lớp",
        "roles": STAFF,
        "keywords": ["thi đua", "chấm điểm", "ký duyệt", "công bố", "xếp hạng lớp"],
        "text": (
            "Dashboard → mục thi đua (tên khác nhau theo vai trò):\n"
            "- Giám thị: \"Chấm Điểm Thi Đua\" cho các lớp.\n"
            "- Hiệu trưởng: \"Ký Duyệt Thi Đua\" → \"✍️ Ký Duyệt & Công Bố\" hoặc \"↩ Trả Lại Giám Thị\" để chấm lại.\n"
            "- Giáo viên: \"Điểm Thi Đua\" để xem kết quả."
        ),
    },
    # ── BAN GIÁM HIỆU ─────────────────────────────────────────────────────
    {
        "id": "bgh_members",
        "title": "BGH: duyệt gia nhập, nhân sự, lớp học",
        "roles": BGH | {"INSPECTOR"},
        "keywords": ["duyệt gia nhập", "nhân sự", "thành viên", "tạo lớp", "quản lý lớp", "tạo tài khoản", "khối 10", "đặt lại mật khẩu", "xóa tài khoản"],
        "text": (
            "- \"Duyệt Gia Nhập\": duyệt yêu cầu tham gia trường, và \"Duyệt học sinh đăng nhập lần đầu\" (chọn nhiều rồi \"✅ Duyệt đã chọn\").\n"
            "- \"Quản Lý Nhân Sự\" (BGH): lọc theo vai trò, sửa thông tin, đặt lại mật khẩu; tạo hàng loạt tài khoản học sinh "
            "theo khối (\"🔄 Tạo / Cập Nhật\", \"⬇️ Xuất CSV / Excel\"); \"🗑️ Xóa TK Không Sử Dụng\".\n"
            "- \"Quản Lý Lớp\" (BGH): \"+ Tạo Lớp\", gán GVCN, xem mã mời lớp."
        ),
    },
    {
        "id": "bgh_config",
        "title": "BGH: cấu hình trường, giờ giấc, camera",
        "roles": BGH,
        "keywords": ["cấu hình", "giờ giấc", "khung giờ", "đổi giờ", "giờ vào", "giờ học", "ca sáng", "ca chiều", "đúng giờ", "nội quy camera", "camera", "trạm camera", "form đăng ký", "trợ lý ai"],
        "text": (
            "- \"Cấu Hình Trường\": đặt khung giờ Sáng / Chiều / Tối (mở cổng, đúng giờ đến, trễ tối đa, giờ ra về, điểm trừ khi trễ, "
            "bật/tắt kiểm tra đồng phục) — đồng bộ ngay với camera; tải file nội quy (PDF/Word) hoặc dán văn bản để AI tạo "
            "bộ lọc lỗi cho camera; bật/tắt trường bắt buộc trong form đăng ký.\n"
            "- \"Trạm Camera\": \"Thêm Trạm Camera\", xem trực tiếp, đổi bố cục lưới.\n"
            "- Nội dung cho trợ lý AI (giới thiệu trường, nội quy, hỏi đáp): mở khung \"Hỏi trợ lý AI\" → bấm nút ⚙."
        ),
    },
]


def _norm(s: str) -> str:
    return unicodedata.normalize("NFC", (s or "").lower())


def sections_for_role(role: str) -> List[Dict]:
    role = (role or "").upper()
    return [g for g in GUIDE if role in g["roles"]]


def guide_text_for_role(role: str) -> str:
    return "\n\n".join(f"## {g['title']}\n{g['text']}" for g in sections_for_role(role))


GENERIC_KEYWORDS = {"hướng dẫn", "sử dụng", "trang web", "chức năng", "ứng dụng", "có gì", "dùng thế nào"}


def best_section(question: str, role: str) -> Dict | None:
    """Chọn mục hướng dẫn khớp nhất (cho chế độ không có AI). Từ khoá chung chung chỉ tính 1 điểm."""
    q = _norm(question)
    best, best_score = None, 0
    for g in sections_for_role(role):
        score = sum(1 if k in GENERIC_KEYWORDS else len(k) for k in g["keywords"]
                    if re.search(rf"(?<!\w){re.escape(_norm(k))}(?!\w)", q))
        if score > best_score:
            best, best_score = g, score
    return best


HOWTO_PATTERN = re.compile(
    r"làm sao|làm thế nào|cách |hướng dẫn|ở đâu|chỗ nào|ở mục|bấm|nút|thế nào để|như thế nào|"
    r"đăng nhập|đăng ký|mật khẩu|liên kết|khiếu nại|xin nghỉ|nghỉ phép|faceid|khuôn mặt|quét mặt|cấu hình|tạo lớp|duyệt",
    re.IGNORECASE,
)
