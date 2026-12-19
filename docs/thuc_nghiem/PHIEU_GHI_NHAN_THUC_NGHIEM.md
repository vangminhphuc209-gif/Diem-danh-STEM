# Phiếu ghi nhận thực nghiệm bổ sung tại cổng (Dự án EduSAMS)

> **Lưu ý tuân thủ Phụ lục VII:** Dùng mã ẩn danh (`HS-01` .. `HS-30`), có phiếu đồng ý tham gia. Số liệu tổng hợp được đưa vào bảng kết quả trên poster, nhưng **không** đưa ảnh có mặt người, tên trường hoặc tên học sinh lên poster.

- **Ngày đo:** `.... / .... / 2026` | **Khung giờ:** `....h.... – ....h....`
- **Điều kiện ánh sáng:** `[ ] Sáng rõ`  `[ ] Râm mát`  `[ ] Buổi tối`
- **Quy định trang phục buổi đo:** `................................................`

---

## A. Đo theo lượt qua cổng: Định danh đa khung (Mục 05) & Đồng phục đơn sắc (Mục 06)
*Quy mô gợi ý: 25–30 học sinh đi bộ tự nhiên qua cổng (1–2 lượt/học sinh, có cả trường hợp mặc đúng và mặc áo khoác/áo khác để kiểm chứng cả 2 chiều).*

| Lượt | Mã ẩn danh | Trang phục thực tế | Máy định danh (bỏ phiếu 6 khung) | Máy chấm đồng phục | Ghi chú |
|---:|---|---|---|---|---|
| 01 | HS-01 | `[ ] Đúng` `[ ] Sai` | `[ ] Đúng` `[ ] Nhầm` `[ ] Chờ XM` | `[ ] OK` `[ ] FAIL` `[ ] SKIP` | |
| 02 | HS-02 | `[ ] Đúng` `[ ] Sai` | `[ ] Đúng` `[ ] Nhầm` `[ ] Chờ XM` | `[ ] OK` `[ ] FAIL` `[ ] SKIP` | |
| ... | ... | ... | ... | ... | |

- **Công thức tổng hợp Mục 05 (theo lượt qua cổng):**
  - `Độ chính xác định danh theo lượt (%) = (Số lượt định danh Đúng / Tổng số lượt N) × 100`
  - `Tỉ lệ gán nhầm (%) = (Số lượt Nhầm / Tổng số lượt N) × 100`
- **Công thức tổng hợp Mục 06 (đồng phục đơn sắc):**
  - `Độ chính xác tổng (%) = (TP + TN) / (TP + TN + FP + FN) × 100`
  - `Tỉ lệ báo vi phạm đúng – Precision (%) = TP / (TP + FP) × 100`

---

## B. Thực nghiệm chống giả mạo 2D có kịch bản (Mục 08)

| Kịch bản thử trước camera (cự ly 0,5–1,5 m) | Số lượt thử | Máy chặn (`FAKE`) | Máy cho qua (`REAL`) | Tỉ lệ đạt (%) |
|---|---:|---:|---:|---|
| 1. Ảnh chân dung in màu trên giấy / thẻ | 30 | | | Chặn: `......%` |
| 2. Ảnh tĩnh mở trên màn hình điện thoại | 35 | | | Chặn: `......%` |
| 3. Video khuôn mặt phát trên màn hình điện thoại | 35 | | | Chặn: `......%` |
| 4. Đối chứng: học sinh thật đi qua bình thường | 50–100 | *(Báo nhầm)* | *(Cho qua đúng)* | Báo nhầm: `......%` |

---

## C. Kiểm chứng đã triệt tiêu cảnh báo khung trống (`K1`) & đo FPS thực tế (Mục 01)

| Bài kiểm tra nhanh (không cần học sinh) | Thời lượng | Chỉ số cần ghi | Kết quả đo mới |
|---|---|---|---|
| 1. Quay cổng trống hoàn toàn (không có người) | 10 phút | Số cảnh báo đồng phục phát sinh *(kỳ vọng = 0)* | `......` cảnh báo |
| 2. Ghi log `[PERF] 30s` khi trạm chạy ổn định | 15–20 phút | FPS trung bình / thấp nhất / cao nhất | TB: `....` · Min: `....` · Max: `....` |
