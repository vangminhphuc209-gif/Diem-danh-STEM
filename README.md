<<<<<<< HEAD
# HỆ THỐNG ĐIỂM DANH STEM (v5.0 Pro)

Hệ thống điểm danh tự động đa mục tiêu kết hợp Thẻ QR + Nhận diện khuôn mặt (OpenCV DNN YuNet + SFace) + Kiểm tra trang phục tự động theo lịch tuần + Anti-Spoofing chống giả mạo + Smart Best-Shot Auto Capture & Background Async I/O.
=======
# Bước 2: Multi-Object Tracking (MOT) & Spatial Fusion

Mình không có quyền push trực tiếp lên repo GitHub của bạn (không có token đăng
nhập), nên đóng gói code ở đây để bạn tải về và tự commit/push. Đã clone repo,
sửa code, và **kiểm tra chạy được** (syntax check + import smoke test + unit
test logic tracker) trước khi giao.

## Có gì mới
>>>>>>> ac4abce16ed9522215379031f144774db664083f

### 1. `tracker.py` (file mới)
- `MultiObjectTracker`: thuật toán theo dõi nhẹ, kết hợp **IoU Tracker** (ưu
  tiên, chính xác khi người đứng gần/giao nhau) + **Centroid Tracker**
  (fallback khi IoU=0, xử lý di chuyển nhanh). Không cần GPU.
- Mỗi người xuất hiện được cấp 1 `track_id` **ổn định**, giữ nguyên qua các
  frame kể cả khi tạm bị che khuất (`max_disappeared` frame).
- `TrackState`: trạng thái độc lập cho mỗi track_id đúng như yêu cầu:
  ```python
  {id, student_id, name, qr_scanned, face_matched,
   uniform_status, is_stranger, status_time}
  ```
- Spatial Fusion helpers: `find_track_for_face()`, `find_track_for_qr()`,
  `link_face()`, `link_qr()`, `link_uniform()`, `ready_for_attendance()` —
  gán QR / khuôn mặt / kết quả trang phục vào **đúng track_id theo tọa độ
  bounding box**, thay vì "người nhận diện gần nhất" (dễ nhầm khi nhiều học
  sinh đứng sát nhau).

<<<<<<< HEAD
## 🌟 Các tính năng nổi bật v5.0 Pro

### 1. Luồng Asynchronous I/O Background Queue (`async_logger.py`)
- **0ms Camera Delay**: Toàn bộ thao tác ghi log điểm danh, ghi file ảnh vi phạm, ghi Google Sheets và SQLite offline buffer được đẩy sang hàng đợi Background Worker Thread.
- **Tự động Retry & Sync**: Tự động ghi vào SQLite khi mất mạng và đồng bộ ngược lên Google Sheets khi mạng phục hồi.

### 2. Multi-Object Tracking & Spatial Fusion (`tracker.py`, `person_detector.py`)
- **Theo dõi 3–8 người cùng lúc**: Duy trì `track_id` ổn định cho từng người đứng trước camera bằng thuật toán IoU + Centroid Tracker.
- **Spatial Fusion**: Gán dữ liệu thẻ QR, khuôn mặt nhận diện và kết quả kiểm tra trang phục chính xác vào từng `track_id` theo tọa độ bounding box.

### 3. Visual Flagging & Smart Best-Shot Capture (`smart_capture.py`)
- **Visual Flagging HUD**: Bounding Box đổi màu động:
  - 🟩 **Xanh lá**: Hợp lệ (Quét thẻ + Khớp mặt + Đúng đồng phục).
  - 🟨 **Vàng**: Đang xử lý / Chờ quét thẻ.
  - 🟥 **Đỏ + Nhấp nháy**: Vi phạm (kèm nhãn lỗi cụ thể).
- **Bộ 2 ảnh bằng chứng Watermarked**: Đóng dấu thời gian, mã HS, tên, lỗi và lưu 2 ảnh (chân dung cận mặt + toàn cảnh hiện trường chỉ điểm lỗi) vào `data/violations/YYYY-MM-DD/`.
- **Cơ chế Debounce**: Mỗi `track_id` chỉ lưu 1 lần cho mỗi loại vi phạm trong phiên di chuyển.

### 4. Kiểm tra trang phục theo lịch tuần (`uniform_checker.py`)
- **Thứ 2**: Trang phục Dân tộc (`TRANG_PHUC_DAN_TOC` - MobileNetV2 TFLite).
- **Thứ 3, 5**: Áo trắng (`AO_TRANG` - HSV Color Analyzer).
- **Thứ 4**: Áo có cổ tự do (SKIP).
- **Thứ 6**: Áo đoàn (`AO_DOAN` - HSV Color Analyzer).
- **Thứ 7, CN**: Ngày nghỉ (SKIP).

### 5. Anti-Spoofing & Liveness Check (`anti_spoofing.py`)
- Phát hiện hành vi giả mạo dùng ảnh in hoặc màn hình điện thoại/tablet bằng phân tích ma trận nhiễu Moiré (FFT), dải màu da HSV và khung viền thiết bị.

### 6. Remote Live Stream & Auto-Reconnect
- **MJPEG Stream Server (Port 8080)**: Xem video live preview từ xa trên trình duyệt thiết bị khác (`http://<IP_may_tinh>:8080`).
- **ThreadedCamera Auto-Reconnect**: Tự động kết nối lại khi rắc cắm camera bị lỏng/ngắt kết nối.

---

## ⌨️ Phím tắt điều khiển trên giao diện

| Phím | Chức năng |
| :--- | :--- |
| **S** | In báo cáo thống kê nhanh ra console (Số HS có mặt/vắng, vi phạm, danh sách track MOT). |
| **R** | Reload tải lại danh sách học sinh & nạp lại nhận diện khuôn mặt từ Google Sheets. |
| **U** | Bật / Tạm dừng kiểm tra trang phục tự động. |
| **T** | Bật / Tắt hiển thị khung debug `track_id` của Multi-Object Tracker. |
| **P** | Tạm dừng / Tiếp tục luồng nhận diện khuôn mặt. |
| **A** | Thêm khuôn mặt mới trực tiếp từ camera live (`[ADD FACE]`). |
| **Q / ESC** | Thoát chương trình an toàn (tự động flush log ngầm). |
=======
### 2. `main.py` (đã sửa)
- **Bước 0 (mới)**: mỗi `MOT_DETECT_INTERVAL` frame, chạy HOG `PersonDetector`
  để lấy toàn bộ body_box trong khung hình rồi cập nhật tracker.
- **Bước 1 (QR)**: mỗi mã QR quét được sẽ tìm `track_id` gần nhất theo tọa độ
  (`obj.rect`) và gán vào track đó.
- **Bước 2 (khuôn mặt)**: mỗi khuôn mặt nhận diện được sẽ tìm `track_id` mà
  tâm khuôn mặt nằm trong body_box, rồi gán danh tính/stranger vào đúng track.
- **Bước 2C (trang phục)** — thay đổi quan trọng nhất: trước đây hệ thống chỉ
  chấm trang phục cho **1 người đầu tiên phát hiện được** mỗi
  `UNIFORM_CHECK_INTERVAL` frame. Giờ khi MOT bật, hệ thống **lặp qua toàn bộ
  track đang active** (tối đa `MOT_MAX_TRACKS`, mặc định 8) và chấm **độc lập,
  đồng thời** cho từng người — đúng yêu cầu "3-8 người cùng lúc, điểm danh độc
  lập cho từng người". Cooldown chống chụp lặp cũng tách riêng theo từng
  `track_id`/`student_id`.
- Khi đã "KHỚP THẺ + KHỚP MẶT" (logic xác minh gian lận cũ vẫn giữ nguyên),
  hệ thống đánh dấu `track.attendance_done = True` cho đúng track_id vật lý đó
  (cooldown riêng `MOT_ATTENDANCE_COOLDOWN`) — cho phép nhiều học sinh điểm
  danh cùng lúc mà không ảnh hưởng nhau.
- Phím tắt mới: **T** = bật/tắt khung debug hiển thị `track_id` + trạng thái
  QR/Mặt/Trang phục trên camera. Phím **S** (thống kê) giờ in thêm danh sách
  các track đang theo dõi.
- Toàn bộ tính năng MOT được bọc `try/except` khi import và khi chạy mỗi
  frame — nếu lỗi (thiếu `numpy`/`opencv-contrib`...) hệ thống **tự động tắt
  MOT và chạy lại như cũ**, không sập chương trình.

### 3. `config.py` (đã thêm)
```python
MOT_ENABLE             = True   # Bat/tat Multi-Object Tracker
MOT_DETECT_INTERVAL    = 3      # Chay HOG PersonDetector cho tracker moi N frame
MOT_MAX_TRACKS         = 8      # Gioi han so nguoi theo doi cung luc
MOT_MAX_DISAPPEARED    = 45     # So frame toi da 1 track duoc giu khi mat dau
MOT_IOU_THRESHOLD      = 0.25   # Nguong IoU de khop track (uu tien)
MOT_MAX_CENTROID_DIST  = 140.0  # px - nguong fallback khop theo centroid
MOT_DRAW_TRACKS        = False  # Mac dinh tat ve debug box track_id (bat bang phim T)
MOT_ATTENDANCE_COOLDOWN = 10    # Giay - tranh commit diem danh lap cho cung track
```
>>>>>>> ac4abce16ed9522215379031f144774db664083f

## Đã kiểm tra
- `python3 -m py_compile tracker.py main.py config.py` → OK.
- `python3 -m pyflakes` → không phát sinh lỗi biến/tên nào từ code mới (chỉ
  còn cảnh báo unused-import có sẵn từ trước trong repo gốc).
- Import thử `main.py` với `opencv-python-headless`, `numpy`, `pyzbar`,
  `gspread`, `oauth2client` đã cài → import thành công, `MOT_LIB_OK = True`.
- Unit test độc lập cho `tracker.py` (không cần camera): xác nhận track_id
  giữ ổn định qua nhiều frame khi người di chuyển nhẹ, track phục hồi đúng
  ID sau khi tạm biến mất, và spatial fusion gán đúng QR + khuôn mặt vào
  cùng 1 track theo tọa độ.

<<<<<<< HEAD
## 🛠️ Cấu trúc các file module

- `main.py`: Luồng camera chính, quản lý giao diện, Spatial Fusion, quét QR, điểm danh & ghi log.
- `async_logger.py`: Background Worker Queue xử lý I/O không block luồng camera.
- `smart_capture.py`: Đánh giá Best-Shot, đóng dấu Watermark và lưu bộ 2 ảnh vi phạm.
- `anti_spoofing.py`: Kiểm tra liveness & chống gian lận khuôn mặt.
- `person_detector.py`: Phát hiện thân người (HOG SVM), trích xuất áo/quần và vẽ Visual Flagging HUD.
- `uniform_checker.py`: Logic kiểm tra trang phục theo lịch tuần.
- `tracker.py`: Multi-Object Tracker theo dõi 3-8 người cùng lúc.
- `face_engine.py`: OpenCV DNN YuNet + SFace engine & ThreadedCamera auto-reconnect.
- `utils.py`: Bộ đếm FPS real-time, NetworkChecker, các hàm vẽ HUD.
- `config.py`: File cấu hình thông số hệ thống và ngưỡng nhận diện.

---

## 📋 Hướng dẫn chạy hệ thống

```bash
# Kiếm tra cú pháp các module
python -m py_compile async_logger.py smart_capture.py anti_spoofing.py person_detector.py uniform_checker.py tracker.py face_engine.py utils.py main.py

# Test thử module trang phục độc lập
python uniform_checker.py --test

# Khởi chạy hệ thống điểm danh chính
python main.py
```
=======
Chưa test được bằng camera thật / Google Sheets thật (không có phần cứng và
thông tin xác thực trong môi trường này) — nên chạy thử `python main.py` ở
máy bạn với vài người đứng cùng lúc trước camera để xác nhận thực tế trước
khi dùng chính thức.

## Cách áp dụng vào repo GitHub của bạn

**Cách 1 — copy trực tiếp (đơn giản nhất):**
1. Copy `tracker.py` vào thư mục gốc của repo (file mới).
2. Ghi đè `main.py` và `config.py` bằng 2 file trong gói này.
3. `git add tracker.py main.py config.py`
4. `git commit -m "Buoc 2: Tich hop Multi-Object Tracking (MOT) & Spatial Fusion"`
5. `git push`

**Cách 2 — dùng patch (nếu bạn đã có thay đổi khác chưa commit):**
```bash
cd Diem-danh-STEM
git apply /duong/dan/toi/step2_mot_spatial_fusion.patch
cp /duong/dan/toi/tracker.py .
git add tracker.py main.py config.py
git commit -m "Buoc 2: Tich hop Multi-Object Tracking (MOT) & Spatial Fusion"
git push
```
(Patch chỉ chứa thay đổi của `config.py`/`main.py`; `tracker.py` là file mới
nên copy trực tiếp.)

## Lưu ý khi test thực tế
- Nếu CPU yếu, tăng `MOT_DETECT_INTERVAL` (VD 5-6) để giảm tải HOG.
- `MOT_IOU_THRESHOLD` thấp hơn → dễ giữ track khi 2 người che nhau nhưng dễ
  nhầm track hơn; tăng lên nếu thấy hệ thống gộp nhầm 2 người thành 1 track.
- Nhấn `T` khi đang chạy để xem trực quan track_id + trạng thái từng người,
  rất hữu ích khi hiệu chỉnh `MOT_IOU_THRESHOLD` / `MOT_MAX_CENTROID_DIST`
  theo camera thực tế của bạn.
>>>>>>> ac4abce16ed9522215379031f144774db664083f
