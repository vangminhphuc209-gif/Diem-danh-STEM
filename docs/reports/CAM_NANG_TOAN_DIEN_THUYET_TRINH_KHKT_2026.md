# CẨM NANG TOÀN DIỆN THUYẾT TRÌNH, MÃ NGUỒN & PHẢN BIỆN KHKT 2026
## Dự án: Hệ thống điểm danh thông minh thông qua nhận diện khuôn mặt và kiểm tra trang phục tự động (EduSAMS)

> **Hình thức dự thi:** Cá nhân (01 học sinh trực tiếp thuyết trình, thao tác Demo và trả lời phản biện)  
> **Lĩnh vực:** Phần mềm hệ thống (Thị giác máy tính tại biên & Khoa học hành vi giáo dục)  
> **Mục đích tài liệu:** Gộp toàn bộ kiến thức từ 3 tài liệu *(Kiến trúc ngược, Giải thích mã nguồn, Cẩm nang thuyết trình & phản biện)* thành **01 bản duy nhất**, bổ sung **Kỹ năng thi KHKT thực chiến** để ôn tập tối nay và thi tốt ngày mai.

---

## MỤC LỤC NHANH
1. [BẢNG CON SỐ VÀNG CẦN NHỚ (CHEAT SHEET 1 TRANG)](#phần-0-bảng-con-số-vàng-cần-nhớ-cheat-sheet-1-trang)
2. [KỊCH BẢN THUYẾT TRÌNH TRỰC TIẾP (60 GIÂY & 4 PHÚT)](#phần-1-kịch-bản-thuyết-trình-trực-tiếp-60-giây--4-phút)
3. [BỨC TRANH TỔNG THỂ KIẾN TRÚC & MỘT NGÀY VẬN HÀNH](#phần-2-bức-tranh-tổng-thể-kiến-trúc--một-ngày-vận-hành)
4. [CHỨC NĂNG HỆ THỐNG & 5 TRỤ CỘT WEB – BACKEND – MOBILE – FAILOVER](#phần-3-chức-năng-hệ-thống--5-trụ-cột-web--backend--mobile--failover)
5. [GIẢI THÍCH MÃ NGUỒN (CHIỀU XUÔI & 4 MẠCH TRUY VẾT NGƯỢC)](#phần-4-giải-thích-mã-nguồn-chiều-xuôi--4-mạch-truy-vết-ngược)
6. [BỘ 10 CÂU HỎI PHẢN BIỆN "ĂN ĐIỂM" (4 NHÓM CHỦ ĐỀ)](#phần-5-bộ-10-câu-hỏi-phản-biện-ăn-điểm-4-nhóm-chủ-đề)
7. [HƯỚNG DẪN KỸ NĂNG THI KHKT THỰC CHIẾN & CHECKLIST 5 PHÚT TRƯỚC GIỜ THI](#phần-6-hướng-dẫn-kỹ-năng-thi-khkt-thực-chiến--checklist-5-phút-trước-giờ-thi)

---

## PHẦN 0. BẢNG CON SỐ VÀNG CẦN NHỚ (CHEAT SHEET 1 TRANG)

*Đọc lướt bảng này 3 lần trước khi vào phòng thi — đây là toàn bộ "vũ khí số liệu" giúp câu trả lời sắc bén và khoa học:*

| Nhóm chỉ số | Con số vàng | Ý nghĩa khi nói với BGK |
|---|---|---|
| **Hiệu năng AI (CPU thuần)** | **25,4 FPS** hiển thị · **33,9 ms**/khung · **11,7% CPU** (đỉnh 23,8%) · **< 2 GB RAM** | Chạy mượt trên máy văn phòng không GPU rời nhờ tách luồng `ThreadedCamera` + `AsyncFaceWorker`. |
| **Độ chính xác** | Định danh **99,09%** (**0 ca nhận nhầm**) · Đồng phục & trang phục dân tộc **> 92,3%** · Chặn giả mạo 2D **98,0%** | Đáp ứng **10/10** tiêu chí thiết kế (Bảng 11). |
| **Xử lý tại biên (Edge AI)** | Chạy khép kín trong mạng LAN nhà trường · **0 đồng** phí AI đám mây | Xử lý toàn bộ AI ngay trên máy trạm, không đẩy ảnh học sinh lên máy chủ bên thứ ba. |
| **Tối ưu mô hình** | `MobileNetV2 TFLite` lượng tử hóa: **27,36 MB → 2,76 MB** (giảm **89,9%**) | Tự thu thập dữ liệu & huấn luyện nhận diện trang phục dân tộc sáng Thứ Hai. |
| **Chi phí phần cứng** | **~1,35 triệu đồng** (tận dụng máy tính trường + camera IP phổ thông) · **0 đồng** phí đám mây | Phù hợp điều kiện trường PTDTNT vùng cao Lai Châu. |
| **Hiệu quả quản lý** | Giảm từ **480 phút → 55 phút/tuần** (giảm **88,5%**) | Giải phóng công sức cho đội cờ đỏ, giám thị, GVCN. |
| **Quy mô thực nghiệm** | **n = 213** học sinh khảo sát · **479 hồ sơ** · **4.075 bản ghi** nhật ký | Đủ cỡ mẫu, dữ liệu thực tế tại trường. |
| **Thống kê JASP (Bảng 14)** | **R² hiệu chỉnh = 0,676** (*p* < 0,001) · **β(Phản hồi tức thì) = 0,386** · **β(Minh bạch) = 0,341** · **β(Giảm áp lực) = 0,178** · McDonald's ω = **0,764–0,858** · VIF = **2,328–2,913** (< 3) · DW = **1,844** | Chứng minh học sinh tự giác điều chỉnh hành vi nhờ minh bạch, không phải vì sợ phạt. |
| **Pháp lý & Bảo mật** | **Luật BVDLCN 91/2025/QH15** · **Thông tư 84/2026/TT-BGDĐT** · Đồng thuận **2 lớp** (PH + HS) · Xóa ảnh vi phạm sau **30 ngày** | Tuân thủ *Privacy-by-Design*, Zero Third-Party Cloud. |

---

## PHẦN 1. KỊCH BẢN THUYẾT TRÌNH TRỰC TIẾP (60 GIÂY & 4 PHÚT)

> **Mẹo bố trí bàn thi (01 học sinh không dùng Poster):** Lợi thế lớn nhất là mạch nói liền mạch, **vừa nói vừa bấm Demo ngay trước mắt BGK**. Xoay màn hình Laptop chếch về phía BGK (hoặc cắm màn hình phụ/máy chiếu), giữ ánh mắt giao tiếp và chỉ gọn vào đúng cửa sổ đang mở.

### 1.1. Kịch bản giới thiệu nhanh 60 giây ("Elevator Pitch" khi BGK đi lướt qua)

> *"Em chào Thầy/Cô ạ! Em là [Họ tên em], học sinh Trường PTDTNT THPT tỉnh Lai Châu. Dự án của em là **EduSAMS** — hệ thống phần mềm điểm danh khuôn mặt kết hợp kiểm tra trang phục tự động, được thiết kế riêng cho đặc thù trường Phổ thông Dân tộc Nội trú (PTDTNT) tại vùng cao.*
>
> *Khác với máy chấm công hay camera AI đám mây trên thị trường, EduSAMS giải quyết đồng thời 3 bài toán:*
> 1. ***Chạy 100% tại biên (Edge AI) trên máy tính văn phòng sẵn có:*** *không cần GPU rời, dùng camera IP phổ thông, tốn 0 đồng phí AI đám mây và xử lý khép kín ngay trong hạ tầng nhà trường.*
> 2. ***Kiểm tra đồng phục theo lịch tuần gắn với bản sắc văn hóa:*** *kết hợp mô hình học sâu `MobileNetV2` lượng tử hóa (`2,76 MB`) do em tự thu thập dữ liệu và huấn luyện để nhận diện trang phục truyền thống các dân tộc vào sáng Thứ Hai, cùng giải thuật `YOLOv8n-Pose + HSV` cho đồng phục các ngày còn lại, kèm trạng thái **Cần đối soát** để không bao giờ kết luận oan cho học sinh.*
> 3. ***Bảo vệ dữ liệu trẻ vị thành niên theo Luật 91/2025/QH15:*** *véc-tơ sinh trắc học lưu khép kín trong mạng LAN nhà trường, xin đồng thuận 2 lớp và tự động xóa ảnh quá hạn.*
>
> *Thực nghiệm tại trường đạt tốc độ hiển thị **25,4 FPS**, độ chính xác định danh **99,09%**, giảm **88,5%** thời gian quản lý nề nếp (từ 480 xuống 55 phút/tuần) và chứng minh qua hồi quy đa biến trên `n = 213` học sinh rằng phản hồi minh bạch bằng ảnh giúp thúc đẩy ý thức tự giác nội tại của học sinh nội trú ạ!"*

### 1.2. Kịch bản thuyết trình chuẩn 4 phút (Độc diễn 01 học sinh + Demo Laptop)

| Thời lượng | Thao tác màn hình Laptop / Hồ sơ | Lời thuyết trình chuẩn (Ngôi thứ nhất "em") |
|---|---|---|
| **0:00 – 0:45**<br>*(Chào hỏi & Đặt vấn đề)* | Ngồi/đứng thẳng, nhìn trực tiếp BGK. Đặt sẵn Quyển Báo cáo mở trang **Bảng 01** trước mặt. | *"Em kính chào Ban Giám khảo ạ! Em là [Họ tên em], tác giả dự án **EduSAMS**. Xuất phát từ thực tế học tập và sinh hoạt tại trường PTDTNT, em nhận thấy công tác điểm danh đầu giờ, kiểm soát giờ đóng cổng nội trú buổi tối (`19:15`) và kiểm tra trang phục — đặc biệt là quy định mặc **trang phục truyền thống dân tộc** vào sáng Thứ Hai — đang tốn trung bình **480 phút/tuần** của đội cờ đỏ và giám thị, nhưng vẫn dễ ghi chép cảm tính gây ức chế cho học sinh. Máy chấm công đơn mục tiêu thì gây ùn tắc giờ cao điểm và không kiểm tra được trang phục; camera AI đám mây lại tốn phí thuê bao hàng tháng và tiềm ẩn rủi ro lộ dữ liệu khuôn mặt học sinh dưới 18 tuổi ra máy chủ bên thứ ba."* |
| **0:45 – 2:00**<br>*(Kiến trúc & 4 Mô-đun AI)* | Bấm **`Alt + Tab`** sang cửa sổ **Live Camera HUD**.<br>Đưa mặt vào khung camera để BGK thấy khung xanh bám sát & FPS mượt mà *(có thể giơ nhanh điện thoại mở ảnh chân dung để biểu diễn chặn giả mạo `SPOOF_SCREEN` trong 5 giây)*. | *"Để lấp khoảng trống đó, em tự thiết kế và lập trình hệ thống **EduSAMS** theo kiến trúc biên 3 tầng khép kín trong mạng LAN với chi phí phần cứng tận dụng máy nhà trường chỉ khoảng **1,35 triệu đồng**. Để chạy mượt trên CPU phổ thông không GPU rời, em tách luồng đọc camera (`ThreadedCamera`) khỏi luồng suy luận bất đồng bộ (`AsyncFaceWorker`) với hàng đợi 1 phần tử. Như Thầy/Cô thấy trực tiếp trên màn hình, mỗi khung hình đi qua 4 mô-đun cốt lõi:*<br>*1) **Nhận diện mặt (`YuNet + SFace`)**: cân bằng sáng cục bộ CLAHE, trích xuất véc-tơ 128 chiều chuẩn L2, đối chiếu Cosine kèm **khoảng cách an toàn Top-2 thích ứng** và bỏ phiếu cửa sổ trượt để không nhận nhầm hai học sinh giống nhau.*<br>*2) **Bám sát đa mục tiêu (`MOT`)**: ghép khung `IoU + khoảng cách tâm` theo dõi đồng thời 3–8 học sinh qua cổng và khóa lặp 10 giây.*<br>*3) **An ninh 2 tầng**: `MiniFASNetV2` chặn ảnh in/màn hình điện thoại, kết hợp phát hiện che khuất ống kính ≥ 60% diện tích.*<br>*4) **Kiểm tra trang phục theo lịch**: `HOG + YOLOv8n-Pose` định vị khớp vai–hông–gối để cắt chuẩn vùng áo/quần; sáng Thứ Hai phân loại trang phục dân tộc bằng `MobileNetV2 TFLite` em tự huấn luyện, các ngày còn lại đo tỷ lệ khớp màu `HSV`; nếu ngược sáng hoặc khó phân định sẽ chuyển sang **Cần đối soát** kèm ảnh chụp."* |
| **2:00 – 3:05**<br>*(Hiệu chỉnh, Demo Web Dashboard & Kết quả kỹ thuật)* | Bấm **`Alt + Tab`** sang **Web Dashboard** (`http://localhost:8000`).<br>Chỉ trạng thái `Camera 1: ONLINE`, tổng `4.075` nhật ký, bấm mở 1 dòng ảnh minh chứng trong 5 giây. | *"Trải qua 3 vòng thử nghiệm từ phòng Lab ra cổng trường thực tế, em đã khắc phục hiện tượng lóa ngược sáng buổi sáng, bổ sung luật đổi đồng phục buổi chiều Thứ Hai và chuẩn hóa luồng RTSP ở cự ly 2 mét. Như Thầy/Cô thấy trên Web Dashboard, kết quả thực nghiệm đáp ứng các tiêu chí thiết kế (Bảng 11): tốc độ hiển thị **25,4 FPS**, độ trễ suy luận mặt **33,9 ms/khung** (CPU trung bình **11,7%**), định danh đạt **99,09%** với 0 ca nhận nhầm, phân loại đồng phục & trang phục dân tộc đạt **> 92,3%** và chặn giả mạo 2D đạt **98,0%**."* |
| **3:05 – 4:00**<br>*(Đạo đức dữ liệu, Thống kê JASP & Kết luận)* | Mở nhanh trang **Bảng 14 (JASP)** & **Bảng 15** trong Quyển Báo cáo (hoặc cửa sổ JASP).<br>Kết thúc bằng giao tiếp mắt tự tin và cúi chào nhẹ. | *"Đặc biệt, tuân thủ **Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15** và **Thông tư 84/2026/TT-BGDĐT**, em xin đồng thuận tự nguyện 2 lớp trên 100% học sinh và phụ huynh tham gia khảo sát (`n = 213`), mở rộng quản lý lũy kế **479 hồ sơ** với **4.075 bản ghi** và tự xóa ảnh vi phạm sau 30 ngày. Hệ thống giảm thời gian quản lý từ **480 xuống 55 phút/tuần (-88,5%)**. Phân tích hồi quy đa biến trên **JASP** (`R² hiệu chỉnh = 0,676; p < 0,001`) khẳng định **Phản hồi tức thì (`β = 0,386`)** và **Tính minh bạch bằng ảnh (`β = 0,341`)** là hai động lực chính giúp học sinh tự giác điều chỉnh hành vi thay vì đối phó. Em cũng thẳng thắn phân tích giới hạn khi học sinh mặc áo khoác mùa đông dày tại Lai Châu (Bảng 15) để định hướng nâng cấp. Em rất mong nhận được câu hỏi và góp ý từ Ban Giám khảo ạ!"* |

---

## PHẦN 2. BỨC TRANH TỔNG THỂ KIẾN TRÚC & MỘT NGÀY VẬN HÀNH

### 2.1. Cách ví von dễ hiểu khi giải thích cho BGK không chuyên sâu IT

Có thể hình dung EduSAMS như **một ngôi trường có bác bảo vệ thông minh**:

| Bộ phận đời thực | Thành phần kỹ thuật | Thư mục mã nguồn |
|---|---|---|
| Người bảo vệ đứng cổng, nhìn mặt & đồng phục từng học sinh | **Trạm Camera AI tại biên (Edge)** | `edge/` |
| Văn phòng nhà trường giữ sổ điểm danh, tính điểm nề nếp | **Máy chủ Backend API (FastAPI + SQLite WAL)** | `backend/` |
| Bảng thông báo, sổ theo dõi cho BGH, giám thị, GVCN, phụ huynh | **Web Dashboard** (SPA cổ điển + bản React mới) | `frontend-web/` |
| Ứng dụng di động nhận thông báo đẩy | **Mobile App** (Flutter – Clean Architecture) | `mobile/` |
| Văn phòng dự phòng tự bật khi máy chủ chính sập/mất điện | **Hệ thống Failover 2 máy chủ** (PowerShell) | `failover/` |

### 2.2. Sơ đồ luồng dữ liệu 2 chiều (Xuôi từ Camera & Ngược từ Màn hình)

```text
[Camera IP] --RTSP--> [Trạm Camera AI (edge/)]
                        │ YuNet + SFace + MOT + MiniFASNetV2 + UniformChecker + QR
                        │ POST /api/v1/s/{school_id}/attendance/sync (kèm station_secret_key)
                        ▼
                      [Backend FastAPI (backend/) <--> SQLite WAL (stem_platform.db)]
                        │ Xác thực trạm -> Tính ca Sáng/Chiều/Tối -> Ghi attendance_logs / security_alerts
                        │ Đẩy tin tức thời qua WebSocket (/ws/{school_id}/live) + REST API
                        ▼
                      [Web Dashboard (frontend-web/) & Mobile App (mobile/)]
                        └─ BGH, Giám thị, GVCN, Phụ huynh xem real-time, đối soát ảnh, xuất báo cáo
```

### 2.3. Kịch bản "Một ngày của hệ thống" (Dùng khi BGK hỏi: *"Mô tả 1 ngày vận hành thực tế"*)
1. **6:45 sáng:** Em An đi qua cổng. Camera gửi khung hình về trạm; `YuNet` phát hiện mặt, `SFace` tạo véc-tơ 128 chiều, khớp điểm Cosine cao hơn ngưỡng `0.50` → nhận diện `"HS001 – An"`. Bộ bám sát `Tracker` giữ `track_id=5`. `MiniFASNetV2` xác nhận mặt thật; `UniformChecker` thấy hôm nay sáng Thứ Hai nên gọi `MobileNetV2 TFLite` → mặc đúng trang phục dân tộc.
2. **Gửi về máy chủ:** Trạm gọi `POST /attendance/sync` kèm `station_secret_key`. Backend đối chiếu `rules_config` thấy 6:45 sớm hơn mốc 7:15 → ghi `ON_TIME` vào `attendance_logs`.
3. **Thông báo tức thời:** Backend phát WebSocket → Dashboard GVCN nhảy tên em An dưới 1 giây; phụ huynh xem được qua app/web.
4. **7:20 sáng:** Em Bình đến sau mốc 7:15 → ghi `LATE` và trừ điểm theo `rules_config`. *(Lưu ý: lỗi đồng phục được ghi RIÊNG là `VIOLATION`, không biến thành đi muộn).*
5. **An ninh cổng:** Một người lạ đứng lảng vảng → `StrangerGate` lọc nhiễu, xác nhận rõ và ổn định qua nhiều khung → Backend ghi `security_alerts`, bật cảnh báo đỏ kèm ảnh cho giám thị (chống lặp 6 giây).
6. **19:15 buổi tối (Nội trú):** Hệ thống tự chuyển luật buổi tối (`>= 18:00`): chỉ kiểm tra giờ đóng cổng 19:15 và quần dài lịch sự, không bắt lỗi áo đồng phục.
7. **Dự phòng máy chủ (nếu triển khai 2 máy):** Nếu triển khai cụm Failover và máy chủ chính gặp sự cố → sau ~1,5 phút máy dự phòng tự động tiếp quản.

---

## PHẦN 3. CHỨC NĂNG HỆ THỐNG & 5 TRỤ CỘT WEB – BACKEND – MOBILE – FAILOVER

### 3.1. 4 Nhóm chức năng cốt lõi cần mở khi Demo trực tiếp
1. **Quản lý hồ sơ & Đồng thuận sinh trắc học (Privacy-by-Design):** Lưu trạng thái đồng thuận 2 lớp trong `biometric_consent_records`. Học sinh chưa đồng thuận hoặc đã rút lại đồng thuận sẽ không bị trích xuất sinh trắc học. Đăng ký 3–5 góc mặt → tạo ma trận véc-tơ 128 chiều lưu vào `faces_embeddings.npz` (khởi động < 5 ms).
2. **Giám sát cổng trường đa nhiệm thời gian thực (Ca sáng & Giờ đóng cổng nội trú 19:15):** Tự động đổi luật trang phục theo thứ & buổi:
   - **Sáng Thứ Hai:** Trang phục truyền thống dân tộc (hoặc áo khoác đồng phục trường).
   - **Chiều Thứ Hai (>= 12:00) & Thứ Tư:** Áo cờ đỏ sao vàng.
   - **Thứ Ba & Thứ Năm:** Áo trắng đồng phục + quần tối màu.
   - **Thứ Sáu:** Áo Đoàn Thanh niên.
   - **Buổi tối (>= 18:00):** Chỉ kiểm tra quần dài lịch sự (`TOI_QUAN_DAI`), không bắt áo đồng phục.
   - **Thứ Bảy & Chủ Nhật:** Nghỉ (`NGHI`).
3. **Bảo đảm an ninh học đường:** Cảnh báo Người lạ (`STRANGER` qua `stranger_filter.py`), chặn giả mạo ảnh/điện thoại (`SPOOF_PHOTO`, `SPOOF_SCREEN`), báo động che khuất ống kính (`CAMERA_OCCLUSION`).
4. **Đối soát minh chứng, Khiếu nại & Xuất báo cáo:** Bấm vào bất kỳ dòng vi phạm hoặc trạng thái *Cần đối soát* để mở ảnh chụp có đóng dấu thời gian (Watermark), duyệt/hủy lỗi oan chỉ với 1 cú nhấp chuột, xuất CSV/VnEdu/PDF.

### 3.2. 5 Trụ cột vận hành Trang Web & Backend (`backend/app/`)
1. **Web SPA không cần cài đặt:** FastAPI phục vụ trực tiếp `frontend-web/app/index.html` tại `http://localhost:8000` (hoặc IP LAN) và ánh xạ an toàn qua **Cloudflare Tunnel** ra tên miền `https://edusams.pro.vn` để giáo viên, giám thị và phụ huynh mở trực tiếp trên trình duyệt điện thoại/máy tính mà không cần cài phần mềm. *(Ngoài bản SPA đầy đủ 5 vai trò trong `app/index.html`, dự án còn có bản giao diện mới `frontend-web/src/` viết bằng React + Vite + Tailwind, hỗ trợ PWA `sw.js`/`manifest.json` và đóng gói Android qua Capacitor).*
2. **Bảo mật & Phân quyền đa trường (Multi-Tenant RBAC):**
   - **Mật khẩu & Token (`core/security.py`, `config.py`):** Mật khẩu băm `PBKDF2` 600.000 vòng + salt ngẫu nhiên. JWT gồm Access Token (1 giờ) và Refresh Token (14 ngày), có `jti` để thu hồi vào `token_blacklist`. Khi chạy Production (`DEBUG=false`), server **từ chối khởi động** nếu `JWT_SECRET` vẫn là giá trị mặc định.
   - **Phân quyền (`core/deps.py`):** `get_current_user` (kiểm tra blacklist), `require_role` (5 vai trò trong trường: `HEADMASTER`, `TEACHER`, `INSPECTOR`, `STUDENT`, `PARENT` + 2 cấp nền tảng: `ADMIN`, `PLATFORM_ADMIN`), `require_school_scope` (cô lập dữ liệu tuyệt đối theo `school_id`). Học sinh đăng nhập lần đầu trả `403 PENDING_LOGIN_APPROVAL` chờ GVCN/BGH duyệt.
   - **Middleware & Bảo vệ file (`main.py`, `upload_access.py`, `rate_limit.py`):** Gắn header bảo mật (`X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `HSTS`, `Cache-Control: no-store`), chống DOM-XSS bằng `escHtml()`. Đồng bộ cookie `access_token` vì thẻ `<img src="/uploads/...">` không gửi header `Authorization`. Chống Path Traversal bằng `is_relative_to(upload_root)`. Học sinh/phụ huynh chỉ xem được ảnh của chính mình/con mình; ảnh CCCD (`idcard_*`) chỉ chủ sở hữu hoặc quản lý được xem. Chống brute-force đăng nhập bằng Rate-Limit cửa sổ trượt (5 lần/phút/IP; sai 5 lần trong 5 phút khóa tạm).
3. **Cập nhật thời gian thực (WebSocket + Live Camera):** Trình duyệt mở WebSocket `/ws/{school_id}/live`. Khi `POST /sync` ghi SQLite xong → gọi `broadcast_to_school()` → trình duyệt chạy `handleLiveWsAttendance()` & `renderLiveAttendanceCards()` cập nhật KPI và danh sách dưới 1 giây không cần F5. Hỗ trợ xem camera trực tiếp qua MJPEG, WebRTC (`go2rtc.yaml`), hoặc `remote_frame_store.py` (lưu khung mới nhất trong RAM cho trạm từ xa: 8 fps khi có người xem, 1 fps khi không có ai).
4. **Cơ sở dữ liệu SQLite WAL tối ưu cao (`database.py`):** Bật `PRAGMA journal_mode=WAL` (nhiều người đọc song song khi camera ghi), `busy_timeout=10000` (chờ khóa 10s tránh lỗi `database is locked`), `foreign_keys=ON`, `cache_size=-64000` (64MB RAM), `temp_store=MEMORY`, `mmap_size=268435456` (256MB).
5. **Hệ sinh thái Router & Dịch vụ nền (`routers/` & `services/`):**
   - **Nhóm Router chính:** Nền tảng & Trường (`platform.py`, `schools.py` — có AI Gemini `/ai-rules/parse` chuyển văn bản nội quy thành JSON luật, `health.py`); Nhân sự (`auth.py`, `users.py`, `students.py`, `classes.py`, `parents.py`); Điểm danh & Camera (`attendance.py`, `cameras.py`, `biometric.py`); Nề nếp (`discipline_criteria.py`, `disputes.py`, `leaves.py`, `honor.py`); Tương tác & Tuân thủ (`websocket.py`, `notifications.py`, `posts.py`, `compliance.py`).
   - **Dịch vụ nền:** `cleanup_service.py`, `backup_service.py`, `vector_service.py`, `rule_parser_service.py`, `telegram_service.py`, `notification_service.py`, `report_service.py`, `camera_stream_service.py`, `tailscale_service.py`.

### 3.3. Ứng dụng Di động (`mobile/`) & Dự phòng 2 máy chủ (`failover/`) *(Hỏi thêm mới nói)*
- **Mobile Flutter (`mobile/app/lib/`):** Tổ chức theo **Clean Architecture** 3 tầng (`domain/`, `data/`, `presentation/` dùng BLoC), ghép phụ thuộc bằng `GetIt` (`injection_container.dart`), tích hợp Firebase đẩy thông báo và mã hóa lưu trữ cục bộ (`core/`).
- **Failover 2 máy chủ (`failover/`, PowerShell):** Mô hình Chính – Dự phòng qua Cloudflare Tunnel (chỉ 1 máy nhận traffic tại một thời điểm để tránh tách đôi file SQLite). `primary_snapshot.ps1` & `standby_sync.ps1` đồng bộ DB + ảnh mỗi 5 phút; `standby_watchdog.ps1` tự tiếp quản nếu máy chính mất phản hồi 3 lần (~1,5 phút); hai máy dùng chung `JWT_SECRET` để người dùng không bị đăng xuất.

---

## PHẦN 4. GIẢI THÍCH MÃ NGUỒN (CHIỀU XUÔI & 4 MẠCH TRUY VẾT NGƯỢC)

### 4.1. Giải thích XUÔI Code — 9 Tệp cốt lõi của Trạm biên & Backend

1. **`edge/config.py` (Cấu hình & Bảo mật khóa):**
   - Tham số nhận diện: `MIN_FACE_SIZE = 26` (bắt từ xa), chốt danh tính khi đủ lớn `RECOG_MIN_FACE_PX = 56` và đủ nét Laplacian `RECOG_MIN_SHARPNESS = 35.0`.
   - Ngưỡng Cosine: `SFACE_COSINE_THRESHOLD = 0.50` (chốt), `FACE_UNCERTAIN_MIN = 0.42` (vùng nghi ngờ), `FACE_TOP2_MARGIN = 0.12`, cửa sổ bỏ phiếu `FACE_VOTE_WINDOW_S = 3.0`, tối thiểu `FACE_VOTE_MIN_HITS = 6`.
   - Vòng đời dữ liệu: `VIOLATION_RETENTION_DAYS = 30` (tự động xóa ảnh vi phạm quá 30 ngày).
   - Tham số MOT: `MOT_MAX_TRACKS = 8`, `MOT_IOU_THRESHOLD = 0.25`, `MOT_MAX_CENTROID_DIST = 140.0`, `MOT_ATTENDANCE_COOLDOWN = 10` giây.
   - Đọc khóa bí mật `STEM_CAMERA_SECRET` từ biến môi trường / `camera.conf`, không hardcode lên mã nguồn.
2. **`edge/face_engine.py` & `edge/face_voter.py` (Nhận diện mặt & Đa luồng):**
   - `ThreadedCamera`: luồng daemon chuyên rút khung hình mới nhất từ RTSP (`CAP_PROP_BUFFERSIZE = 1`), tự kết nối lại theo giãn cách lũy tiến → chống ứ đọng buffer.
   - `AsyncFaceWorker`: dùng `queue.Queue(maxsize=1)`. Khi `submit_frame()` gọi mà AI chưa xong khung cũ, nó **bỏ khung cũ, nạp khung mới nhất** → giữ giao diện luôn 25,4 FPS dù suy luận mất 33,9 ms.
   - `FaceEngine.recognize()`: Kiểm tra sáng → cân bằng `CLAHE` nếu tối/ngược sáng → `YuNet` tìm mặt + 5 điểm mốc → `alignCrop()` xoay thẳng → `SFace` trích véc-tơ 128 chiều chuẩn L2 (`‖v‖₂ = 1`) → nhân ma trận `sims = self.known_encs_matrix @ v` (< 0,1 ms) → kiểm tra ngưỡng + `margin = top_sim - runner_up_sim`.
   - `FaceVoter`: gom phiếu theo `track_id` trong 3,0 giây; chỉ chốt khi cùng 1 mã HS xuất hiện ≥ 6 lần, chiếm ≥ 80% số phiếu và Cosine trung bình ≥ 0,55.
3. **`edge/tracker.py` (Bám sát đa mục tiêu `MultiObjectTracker`):**
   - Ghép hộp người 2 tầng: ưu tiên chồng lấp diện tích `_iou() >= 0.25`; nếu bước nhanh không giao nhau thì ghép theo khoảng cách tâm Euclid `_dist() <= 140 px`.
   - `link_face()`, `link_uniform()`, `link_spoof()` hợp nhất không gian vào đúng `track_id`; `ready_for_attendance()` áp khóa lặp 10 giây.
4. **`edge/anti_spoofing.py` & `edge/occlusion_detector.py` (An ninh 2 tầng):**
   - `AntiSpoofingDetector`: Tầng 1 mở rộng khung mặt **gấp 2,7 lần** (`_get_expanded_box(scale=2.7)`) đưa vào `MiniFASNetV2` (`80×80 px`, ~1,6 ms/CPU) phân loại `[Paper Photo, Real Face, Screen Photo]`. *(Mở rộng 2,7 lần để mạng nhìn thấy viền điện thoại, mép giấy, ngón tay cầm ảnh, ánh lóa màn hình).* Tầng 2 dự phòng toán học không bao giờ sập (`_infer_heuristic()`): dùng FFT 2D bắt vân Moiré màn hình, phương sai Laplacian và `glare_ratio`. Bình chọn `check_liveness()` trên cửa sổ 16 khung (chỉ phạt khi ≥ 75% phiếu trên tối thiểu 8 khung báo giả) + tỷ lệ thị sai 3D mũi–mắt (`parallax_ratio`).
   - `CameraOcclusionDetector`: chia lưới ô đo độ tối, tương phản, mật độ cạnh Canny và Laplacian; nếu ≥ 60% diện tích mất chi tiết liên tục ~5 giây → báo động phá hoại/che camera.
5. **`edge/uniform_checker.py`, `uniform_color_analyzer.py`, `uniform_trainer.py`:**
   - `get_today_rule()` tự chọn luật theo Thứ & Giờ.
   - `HOG PersonDetector` loại cảnh trống & người bị cắt sát mép (`edge_m = 6 px`) → `YOLOv8n-Pose` tìm khớp vai–hông–gối cắt chuẩn vùng áo/quần (bỏ nhiễu balô/nền; tự bỏ kiểm tra quần nếu camera chỉ thấy từ thắt lưng trở lên `waist_up_auto_ignore_pants`). `_detect_school_jacket()` nhận diện áo khoác đồng phục trường (ngực/vai trắng, thân xanh đậm).
   - Huấn luyện trang phục dân tộc (`uniform_trainer.py`): Học chuyển giao `MobileNetV2` (ImageNet) → `GlobalAveragePooling2D -> Dense(256) -> Dropout(0.4) -> Dense(128) -> Dropout(0.3) -> Dense(2, Softmax)`. Pha 1 đóng băng 15 epoch (`LR=1e-3`), Pha 2 tinh chỉnh 10 epoch (`LR=1e-5`), lượng tử hóa sang `uniform_model_v2.tflite` (27,36 MB → **2,76 MB**, giảm 89,9%).
6. **`edge/smart_capture.py`:** Chấm độ nét khung hình, đóng dấu Watermark thời gian, nén & ghi đĩa JPEG bất đồng bộ qua `ThreadPoolExecutor` (luồng camera tốn **0 ms** chờ ổ cứng), có `_retention_loop()` tự xóa ảnh quá 30 ngày.
7. **`edge/server_bridge.py`:** Cầu nối đồng bộ giữa trạm camera và Backend: `sync_attendance()` gửi sự kiện điểm danh/cảnh báo lên `POST /attendance/sync` kèm khóa trạm; `_heartbeat_loop()` gửi ping định kỳ giữ trạng thái `ONLINE` trên Dashboard và tự cập nhật link RTSP khi Admin đổi từ xa; `sync_faces_from_server()` (định kỳ 10 phút) tải ảnh học sinh mới về `edge/data/faces/`; `fetch_runtime_config()` (mỗi 60 giây) đồng bộ cấu hình bật/tắt kiểm tra đồng phục từ máy chủ.
8. **`edge/supervisor.py` & `edge/net_discovery.py`:** `MultiCameraSupervisor` chạy song song N camera (mỗi camera 1 tiến trình `main.py`), watchdog tự khởi động lại khi treo. `net_discovery.py` dò camera RTSP cổng 554 trong LAN và tự sửa URL khi router đổi IP dựa theo địa chỉ MAC.
9. **`backend/app/routers/attendance.py` (`POST /sync`):** Giới hạn tần suất (200 req/60s/IP) → xác thực `station_secret_key` → tìm học sinh (`student_id` / `qr_token` / `student_code`) → xử lý Người lạ (`security_alerts`) hoặc Học sinh hợp lệ (xác định ca, chấm đúng giờ/muộn, ghi riêng lỗi đồng phục, chống ghi trùng, lưu `attendance_logs`) → `broadcast_to_school()` qua WebSocket + báo phụ huynh.

### 4.2. Giải thích NGƯỢC Code — 4 Mạch truy vết từ Màn hình về dòng lệnh Python
*(BGK rất hay chỉ vào màn hình và hỏi: "Cái này từ đâu ra? Lần ngược code cho thầy xem!")*

1. **Mạch #1 — Vừa đi qua cổng đã nhảy tên & trạng thái Đúng giờ/Đi trễ trên Web:**
   `renderLiveAttendanceCards()` & `handleLiveWsAttendance()` (`index.html`) ⬅️ WebSocket `/ws/{school_id}/live` (`websocket.py`) ⬅️ `broadcast_to_school()` sau khi `edge_sync()` (`attendance.py`) ghi bảng `attendance_logs` ⬅️ `ServerBridge.sync_attendance()` (`server_bridge.py`) ⬅️ `MultiObjectTracker.ready_for_attendance()` (khóa 10s) & `FaceVoter.decide()` ⬅️ `FaceEngine.recognize()` (`M @ v`).
2. **Mạch #2 — Bấm vào dòng nhật ký bật ra ảnh minh chứng có Watermark:**
   `openAttendanceProofModal()` (`index.html`) ⬅️ `serve_upload_file()` (`main.py`, kiểm tra quyền & Path Traversal) ⬅️ giải mã `proof_image_base64` tại `edge_sync()` ⬅️ `SmartCaptureEngine.capture_best_shot()` + `add_watermark()` ghi bất đồng bộ qua `ThreadPoolExecutor` (`smart_capture.py`, tự xóa sau 30 ngày).
3. **Mạch #3 — Buổi tối 19:18 báo `Trễ (19:18 > 19:15)` nhưng vẫn `✓ Đúng Đ.Phục` dù mặc áo tự do:**
   Huy hiệu trên Web đọc từ `status` & `uniform_status` trong `attendance_logs` ⬅️ `edge_sync()` đọc `schools.rules_config` thấy `19:18 > 19:15` nên gán `LATE` ⬅️ Tại trạm biên, `UniformChecker.predict()` gọi `get_today_rule()` thấy giờ `>= 18:00` nên tự chuyển sang luật `TOI_QUAN_DAI` (chỉ kiểm tra quần dài, không bắt áo sơ mi trắng).
4. **Mạch #4 — Học sinh mới nộp ảnh qua QR trên Web, Camera tự nhận ra mà không cần tắt mở lại app:**
   Camera tự gọi đúng tên HS mới ⬅️ `FaceEngine.check_for_updates()` phát hiện thư mục `edge/data/faces/` đổi chữ ký → gọi `reload()` trích xuất bổ sung vào `faces_embeddings.npz` (Hot-Reload) ⬅️ `ServerBridge.sync_faces_from_server()` định kỳ gọi `GET /students/embeddings` tải ảnh các HS đã có đồng thuận hợp lệ trong `biometric_consent_records`.

---

## PHẦN 5. BỘ 10 CÂU HỎI PHẢN BIỆN "ĂN ĐIỂM" (4 NHÓM CHỦ ĐỀ)

> **Nguyên tắc vàng:** **Không bao giờ cãi hoặc che giấu giới hạn kỹ thuật.** Khi BGK chỉ ra hạn chế, hãy mỉm cười xác nhận: *"Dạ Thầy/Cô nhận xét rất chính xác ạ, em cũng đã ghi nhận rõ điều này tại Bảng 15 của báo cáo và thiết kế cơ chế xử lý an toàn như sau..."*

### Nhóm A — Kỹ thuật AI & Thuật toán
- **Câu 1: YuNet, SFace, YOLOv8n-Pose, MiniFASNetV2 đều là mã nguồn mở có sẵn. Đóng góp sáng tạo thực sự của em là gì?**
  - *Trả lời:* Trong kỹ thuật phần mềm hệ thống tại biên, em không huấn luyện lại mô hình nhận diện mặt từ đầu (vì cần hàng triệu ảnh & siêu máy tính). Đóng góp của em nằm ở **4 điểm**: (1) Tự thu thập dữ liệu, huấn luyện học chuyển giao & lượng tử hóa `uniform_model_v2.tflite` (`2,76 MB`) cho trang phục dân tộc học đường + cắt vùng `HOG + YOLOv8n-Pose` loại nhiễu balô/mép khung + hiệu chỉnh màu `HSV`; (2) Thiết kế kiến trúc bất đồng bộ hàng đợi 1 phần tử (`AsyncFaceWorker`) + khoảng cách Top-2 thích ứng + bỏ phiếu đa khung theo vết `MOT`, giúp chạy 5 mạng AI trên CPU văn phòng đạt 25,4 FPS và 0 ca nhận nhầm; (3) Thiết kế kiến trúc xử lý AI khép kín tại biên không phụ thuộc dịch vụ đám mây bên thứ ba, kết hợp phân quyền đa vai trò RBAC/JWT và tuân thủ *Privacy-by-Design*; (4) Cơ chế trạng thái trung gian **Cần đối soát** kèm ảnh minh chứng, chuyển từ "phán quyết cứng nhắc" sang "hỗ trợ giáo dục minh bạch, nhân văn".
- **Câu 2: Tại sao công thức Cosine em chỉ nhân tích vô hướng `A · B`? Và tại sao cần ngưỡng khoảng cách Top-2?**
  - *Trả lời:* Công thức đầy đủ là $(A \cdot B) / (\|A\|_2 \cdot \|B\|_2)$. Vì em đã chuẩn hóa L2 mọi véc-tơ 128 chiều về độ dài 1 ($\|A\|_2 = \|B\|_2 = 1$), mẫu số bằng 1 nên phép tính rút gọn thành 1 phép nhân ma trận `M @ v` trên NumPy tốn **< 0,1 ms**. Còn **khoảng cách Top-2** giúp chống nhận nhầm anh chị em ruột hoặc học sinh có nét mặt giống nhau (cả hai cùng vượt ngưỡng cơ sở, ví dụ 0,53 và 0,49): buộc ứng viên số 1 bỏ xa ứng viên số 2 khoảng `0,08–0,12` ở vùng biên (nới xuống `0,04` khi điểm rất cao `≥ 0,60`) + bỏ phiếu 3 giây → triệt tiêu số ca nhận nhầm xuống **0 lượt**.
- **Câu 3: Mùa đông Lai Châu rất lạnh, sương mù nhiều, học sinh mặc áo phao dày che kín đồng phục thì xử lý thế nào?**
  - *Trả lời:* Em đã phân tích rõ ở Bảng 15 và giải quyết 2 lớp: (1) Áo khoác đồng phục chính thức của trường (trắng – xanh dương đậm) đã có hàm `_detect_school_jacket()` nhận diện hợp lệ từ Thứ Hai–Thứ Sáu; (2) Ngày rét đậm mặc áo phao dân dụng dày: hệ thống vẫn điểm danh chuyên cần bình thường, còn trang phục dưới ngưỡng tự tin sẽ chuyển sang **Cần đối soát** (hoặc cán bộ bật chế độ tạm miễn kiểm tra áo ngoài theo thời tiết) để bảo vệ sức khỏe học sinh và không trừ điểm oan.
- **Câu 4: Tại sao dùng SQLite mà không dùng MySQL/PostgreSQL? Nhiều camera cùng ghi có bị `database is locked` không?**
  - *Trả lời:* Ở quy mô 1 trường PTDTNT (1–3 cổng, vài trăm HS), ưu tiên số 1 là dễ triển khai & bảo trì cho giáo viên Tin học — SQLite chỉ là 1 file duy nhất, không cần quản trị DB phức tạp. Khi bật `PRAGMA journal_mode=WAL`, `busy_timeout=10000` và tách ảnh ra tệp nhị phân riêng, tốc độ ghi chỉ vài ms. Em cũng lường trước giới hạn Single-Writer khi nhân rộng liên trường toàn tỉnh nên đã thiết kế sẵn khả năng đổi chuỗi kết nối sang **PostgreSQL 15** trong `docker-compose.yml` và `config.py` mà không cần sửa kiến trúc API.

### Nhóm B — Triển khai thực địa, Phần cứng & Chi phí
- **Câu 5: Bảng 04 dự toán máy Core i5 thế hệ 8 (RAM 8 GB), nhưng thực nghiệm đo trên Core i5-12450HX (RAM 16 GB). Xuống máy cũ có giật không?**
  - *Trả lời:* Em đã công khai minh bạch chênh lệch này ở dòng 04 Bảng 15. Trên máy đo, toàn bộ tiến trình EduSAMS chỉ dùng **11,7% CPU** (đỉnh 23,8%) và **< 2 GB RAM** (~1.973 MB). Khi sang CPU thế hệ 8 (chậm hơn ~2–2,5 lần), CPU chỉ khoảng 30–50% và RAM 8 GB vẫn dư hơn 4 GB. Hơn nữa nhờ `ThreadedCamera` tách luồng, hiển thị vẫn mượt dù worker AI chậm hơn vài ms.
- **Câu 6: Mất điện toàn trường buổi sáng thì điểm danh kiểu gì?**
  - *Trả lời:* Khi mất điện lưới, các thiết bị tại cổng sẽ tắt nếu không có nguồn dự phòng. Vì công suất hệ thống rất nhỏ (1 camera IP 6–10W + switch nhỏ + laptop có sẵn pin 3–4 tiếng), chỉ cần thêm **1 bộ lưu điện UPS văn phòng (~800.000đ)** cấp nguồn cho camera & switch là duy trì trọn ca sáng; trường hợp bất khả kháng nhất vẫn có phương án dự phòng kiểm diện tại lớp.

### Nhóm C — Tâm lý học hành vi & Thống kê JASP
- **Câu 7: Tại sao khảo sát `n = 213` không chia nửa trường làm nhóm đối chứng (Control Group)?**
  - *Trả lời:* Đặc thù trường PTDTNT là học sinh ăn ở nội trú khép kín và đi qua chung 1 cổng kiểm soát, chung 1 quy chế thi đua tuần. Tách nửa trường chấm AI – nửa trường chấm tay sẽ gây **hiệu ứng lan tỏa chéo (spillover effect)** và tâm lý so bì thiếu công bằng. Do đó em dùng thiết kế khảo sát ẩn danh 2 giai đoạn trên cùng tập mẫu `n = 213` kết hợp hồi quy đa biến JASP để bóc tách tác động của từng đặc tính hệ thống.
- **Câu 8: Giải thích Bảng 14: Tại sao dùng McDonald's ω thay vì Cronbach's α? R² = 0,676, β và VIF 2,328–2,913 nói lên điều gì?**
  - *Trả lời:*
    - **McDonald's ω** khắc phục giả định cứng nhắc *tau-equivalence* của Cronbach's α nên ước lượng độ tin cậy thang đo chính xác hơn (cả 4 thang đo đạt **0,764–0,858**, rất tốt).
    - **R² hiệu chỉnh = 0,676** (*F*(3, 209) = 148,68; *p* < 0,001): 3 đặc tính của EduSAMS giải thích được **67,6%** sự biến thiên về mức độ tự giác tuân thủ nội quy (`KL`).
    - **Hệ số chuẩn hóa β:** Tác động mạnh nhất là **Phản hồi tức thì (`β = 0,386`)**, tiếp theo là **Tính minh bạch & công bằng nhờ ảnh minh chứng (`β = 0,341`)** và **Giảm áp lực giám sát thủ công (`β = 0,178`)** — khớp với *Thuyết Tự quyết (Ryan & Deci, 2020)*: học sinh chuyển từ "sợ bị phạt" sang "tự giác thực hiện".
    - **VIF = 2,328–2,913 (< 3)** và **Durbin-Watson = 1,844 (~2)**: khẳng định không có đa cộng tuyến nghiêm trọng và không tự tương quan phần dư.

### Nhóm D — Pháp lý, Đạo đức nghiên cứu & Hạ tầng Demo
- **Câu 9: Dữ liệu khuôn mặt học sinh THPT là dữ liệu nhạy cảm của trẻ vị thành niên. Làm sao không vi phạm Luật 91/2025/QH15 & Thông tư 84/2026/TT-BGDĐT?**
  - *Trả lời:* Áp dụng *Privacy-by-Design* qua **4 lớp bảo vệ**: (1) Giai đoạn 1 (04–08/2026) chỉ lập trình & tự thử trên mặt mình; đến 10/2026 có phê duyệt nhà trường & chữ ký đồng thuận 2 lớp (PH + HS) mới thu mẫu; (2) Không ép buộc, không phân biệt đối xử, cho phép rút đồng thuận bất cứ lúc nào; (3) Xử lý cục bộ trên RAM, lưu véc-tơ 128 chiều trong mạng LAN (*Zero Third-Party Cloud*); (4) Tự động xóa vĩnh viễn ảnh vi phạm sau 30 ngày, làm mờ mặt & ẩn danh mã HS trên mọi báo cáo.
- **Câu 10: Thấy mã QR có tên miền `edusams.pro.vn` (Cloudflare Tunnel) và `config.py` có `SPREADSHEET_ID`. Vậy hệ thống có bị lộ dữ liệu lên đám mây bên thứ ba không?**
  - *Trả lời:* Toàn bộ dữ liệu (`stem_platform.db`, `faces_embeddings.npz`) và quá trình suy luận AI đều chạy vật lý 100% trên máy trạm tại trường, không gọi API nhận diện mặt của bên thứ ba. Cloudflare Tunnel chỉ đóng vai trò đường hầm mã hóa HTTPS giúp giáo viên, phụ huynh truy cập xem Dashboard `edusams.pro.vn` mà không phải mở cổng mạng nguy hiểm; còn `SPREADSHEET_ID` là tính năng gửi phụ (legacy) đã tắt mặc định khi không cấu hình khóa.

---

## PHẦN 6. HƯỚNG DẪN KỸ NĂNG THI KHKT THỰC CHIẾN & CHECKLIST 5 PHÚT

### 6.1. Chiến thuật tối nay (Đêm trước ngày thi)
1. **TUYỆT ĐỐI KHÔNG SỬA CODE PHÚT CHÓT!** Nếu hệ thống hiện tại đang chạy ổn định, hãy đóng băng mã nguồn. Chỉ chạy thử đúng 1 lượt quy trình Demo hoàn chỉnh (mở camera → nhận mặt → giơ điện thoại thử `SPOOF_SCREEN` → xem Web Dashboard → mở ảnh minh chứng).
2. **Tập nói thành tiếng đúng 2 lần** với đồng hồ bấm giờ:
   - Lần 1: Bản 60 giây (đảm bảo không quá 65 giây).
   - Lần 2: Bản 4 phút kèm bấm `Alt + Tab` thật trên Laptop (đảm bảo không quá 4 phút 15 giây).
3. **Ngủ sớm trước 23:00:** Thi KHKT là cuộc đua phản xạ và sự tỉnh táo khi bị hỏi xoáy; một cái đầu tỉnh táo quan trọng hơn việc thức đêm học vẹt thêm vài dòng code.

### 6.2. Kỹ năng thuyết trình & Làm chủ sân khấu (01 học sinh)
- **Tốc độ & Ngữ điệu:** Nói chậm hơn bình thường khoảng **10–15%**, rõ chữ, nhấn giọng vào các **từ khóa và con số vàng** (*"25,4 FPS"*, *"99,09%"*, *"0 ca nhận nhầm"*, *"giảm 88,5%"*, *"R² = 0,676"*). Ngắt nghỉ 1 giây sau mỗi ý lớn để BGK kịp ghi chép.
- **Ánh mắt & Tay:** Nhìn lần lượt từng giám khảo trong hội đồng (không chỉ nhìn 1 người và không dán mắt vào màn hình Laptop). Khi chỉ lên màn hình Demo, dùng **cả bàn tay khép gọn** hoặc con trỏ chuột di chậm, tránh chỉ trỏ gấp gáp.
- **Tư thế:** Đứng/ngồi thẳng lưng, mỉm cười tự tin ngay từ câu chào đầu tiên. Thần thái bình tĩnh cho BGK cảm giác: *"Học sinh này thực sự tự làm nên nắm sản phẩm trong lòng bàn tay."*

### 6.3. Kỹ năng "hóa giải" câu hỏi khó & Sự cố bất ngờ
- **Công thức trả lời 3 bước (áp dụng cho mọi câu hỏi):**
  1. **Xác nhận / Cảm ơn (3 giây):** *"Dạ em cảm ơn câu hỏi rất hay của Thầy/Cô ạ!"* (Vừa lịch sự, vừa cho não 3 giây sắp xếp ý).
  2. **Trả lời thẳng vào trọng tâm (20–30 giây):** Đi thẳng vào câu trả lời, kèm **1 con số hoặc 1 tên hàm/file cụ thể** để chứng minh mình làm thật.
  3. **Chốt gọn & mở rộng (5–10 giây):** Nhấn lại lợi ích thực tiễn hoặc cách xử lý an toàn.
- **Nếu gặp câu hỏi KHÔNG BIẾT hoặc CHƯA LÀM:**
  - Tuyệt đối **không bịa, không vòng vo, không cãi**.
  - Mẫu câu ghi điểm trung thực khoa học: *"Dạ đây là một góc nhìn rất sâu mà trong phạm vi thời gian hiện tại em chưa triển khai/kiểm chứng tới ạ. Em xin ghi nhận góp ý quý báu này vào Nhật ký nghiên cứu để tiếp tục hoàn thiện ở phiên bản tiếp theo. Hiện tại trong hệ thống, em đang xử lý phần liên quan nhất bằng cách..."*
- **Kế hoạch B nếu Demo gặp trục trặc (camera lag, đèn hội trường quá tối/chói):**
  - Giữ bình tĩnh, mỉm cười: *"Dạ ánh sáng hội trường hơi ngược sáng so với cổng trường thực tế, em xin phép mở ngay nhật ký & ảnh minh chứng thực nghiệm 4.075 lượt đã ghi tại trường trên Web Dashboard để Thầy/Cô quan sát rõ hơn ạ!"* — Luôn có sẵn **cửa sổ Web Dashboard** và **Hồ sơ ảnh minh chứng** để chuyển mượt mà không bị lúng túng.

### 6.4. Checklist 5 phút trước khi Giám khảo tới bàn Demo
1. **Hạ tầng mạng & nguồn điện khi Demo:**
   - Chuẩn bị kết nối mạng ổn định (ưu tiên nối dây LAN / Wi-Fi riêng ổn định cho laptop và camera để luồng RTSP không bị giật rớt).
   - Cắm sạc nguồn Laptop, tắt thông báo (Do Not Disturb / Focus Assist), tắt chế độ ngủ màn hình (Sleep = Never).
2. **Mở sẵn đúng 3 cửa sổ để bấm `Alt + Tab` trong 1 giây:**
   - **Cửa sổ 1:** Trình duyệt mở sẵn `http://localhost:8000` ở trạng thái `Camera 1: ONLINE`, đặt sẵn con trỏ chuột gần 1 dòng nhật ký để bấm bật popup **Ảnh minh chứng có Watermark**.
   - **Cửa sổ 2:** Cửa sổ **Live Camera HUD** đang nhận diện mượt khuôn mặt của chính em. Đặt sẵn bên cạnh Laptop 1 chiếc điện thoại mở sẵn ảnh chân dung để biểu diễn chặn giả mạo `SPOOF_SCREEN` trong 5 giây.
   - **Cửa sổ 3:** Trình soạn thảo code mở sẵn 3 tab: `face_engine.py`, `uniform_checker.py`, `server_bridge.py` + mở sẵn phần mềm **JASP** ở bảng kết quả hồi quy `n = 213`.
3. **Bố trí tài liệu giấy gọn bên tay thuận:**
   - Quyển **Báo cáo chính thức** (đánh dấu sẵn thẻ giấy ở **Bảng 01**, **Bảng 11**, **Bảng 14**, **Bảng 15** để lật ra trong 2 giây).
   - Quyển **Hồ sơ Ảnh minh chứng**.
   - Cặp bìa đựng **Nhật ký nghiên cứu (Lab Notebook)** + **Giấy xác nhận thực nghiệm của BGH** + **Tập phiếu đồng thuận gốc của Phụ huynh & Học sinh** (chỉ mở xuất trình khi Hội đồng yêu cầu).

---
*Chúc em bình tĩnh, tự tin và tỏa sáng trong buổi thuyết trình KHKT ngày mai!*
