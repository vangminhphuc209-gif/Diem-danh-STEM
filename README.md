# HỆ THỐNG ĐIỂM DANH STEM (v5.0 Pro)

Hệ thống điểm danh tự động đa mục tiêu kết hợp Thẻ QR + Nhận diện khuôn mặt (OpenCV DNN YuNet + SFace) + Kiểm tra trang phục tự động theo lịch tuần + Anti-Spoofing chống giả mạo + Smart Best-Shot Auto Capture & Background Async I/O.

---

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

---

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
