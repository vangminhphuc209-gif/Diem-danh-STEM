# PHIẾU NHẬN XÉT, ĐÁNH GIÁ VÀ CHẤM ĐIỂM BÁO CÁO KHOA HỌC KỸ THUẬT

- **Tên dự án:** *Hệ thống điểm danh thông minh thông qua nhận diện khuôn mặt và kiểm tra trang phục tự động (EduSAMS)*
- **Loại hình dự án:** Dự án Kỹ thuật (Hệ thống phần mềm / Hệ thống nhúng & Thị giác máy tính tại biên)
- **Quy mô báo cáo đánh giá:** 16 trang (Phần A đến Phần G)
- **Căn cứ đánh giá:** Khung tiêu chí chấm Dự án Kỹ thuật – Cuộc thi Nghiên cứu Khoa học, Kỹ thuật dành cho học sinh trung học (theo chuẩn ViSEF / Thông tư của Bộ GD&ĐT)
- **Ngày đánh giá:** 10/12/2026

---

## I. TỔNG HỢP KẾT QUẢ CHẤM ĐIỂM

### 1. Điểm đánh giá cuốn Báo cáo kết quả nghiên cứu (Thang 100 điểm)

> **TỔNG ĐIỂM: 89,0 / 100 điểm**
> **Xếp loại hồ sơ:** **Xuất sắc** *(Đạt tầm Giải Nhất cấp Tỉnh; đủ năng lực cạnh tranh Giải Nhì – Giải Nhất cấp Quốc gia nếu khắc phục triệt để các lỗi chế bản và bổ sung kiểm chứng cấu hình phần cứng thấp).*

### 2. Bảng chấm điểm chi tiết theo từng tiêu chí

| TT | Nhóm tiêu chí & Nội dung chấm chi tiết | Điểm tối đa | Điểm đạt | Nhận xét tóm tắt của Giám khảo |
| :-: | :--- | :-: | :-: | :--- |
| **1** | **Vấn đề nghiên cứu & Mục tiêu kỹ thuật** | **15,0** | **14,0** | **Rất sắc nét, trúng thực tiễn đặc thù** |
| 1.1 | Xác định nhu cầu thực tiễn, khoảng trống công nghệ và bối cảnh đặc thù (PTDTNT vùng cao) | 5,0 | 5,0 | Nêu bật số liệu thực tế (480 phút/tuần), đặc thù trang phục dân tộc và hạ tầng mạng miền núi. |
| 1.2 | Mục tiêu kỹ thuật định lượng và phạm vi nghiên cứu | 5,0 | 4,5 | Có các ngưỡng rõ ràng ($\ge 20$ FPS, $< 100$ ms, $\ge 95\%$, $\ge 90\%$, 0 ms chặn luồng). |
| 1.3 | Xác định ràng buộc & giới hạn kỹ thuật (phần cứng, cự ly, ánh sáng, pháp lý) | 5,0 | 4,5 | Ràng buộc chặt chẽ với Luật BVDLCN 91/2025/QH15 và chi phí phần cứng phổ thông. |
| **2** | **Thiết kế & Phương pháp kỹ thuật** | **25,0** | **22,5** | **Kiến trúc bài bản, lựa chọn công nghệ hợp lý** |
| 2.1 | Phân tích giải pháp hiện hành và biện luận lựa chọn công nghệ (Bảng 01, Bảng 02) | 6,0 | 5,5 | So sánh có căn cứ học thuật (YuNet, SFace, MiniFASNetV2, YOLOv8n-Pose, MobileNetV2 TFLite). |
| 2.2 | Kiến trúc hệ thống xử lý tại biên 3 tầng, đa luồng bất đồng bộ và CSDL SQLite WAL | 8,0 | 7,5 | Thiết kế `AsyncFaceWorker` queue=1, tách ảnh nhị phân, tự đồng bộ bù 3 pha rất chuyên nghiệp. |
| 2.3 | Cơ sở toán học của các mô-đun cốt lõi (Cosine + Top-2 margin, IoU, HSV, TFLite) | 6,0 | 5,0 | Công thức chuẩn xác; cơ chế 3 điều kiện chốt danh tính và trạng thái *"Cần đối soát"* rất thực tế. |
| 2.4 | Thiết kế quy trình đạo đức nghiên cứu, bảo mật khóa và bảo vệ dữ liệu cá nhân | 5,0 | 4,5 | Tách biến môi trường `config.py`, đồng thuận 4 bước, hỗ trợ thu hồi `REVOKED` và tự xóa ảnh định kỳ. |
| **3** | **Thực hiện: Xây dựng, Thử nghiệm & Xử lý dữ liệu** | **25,0** | **21,0** | **Đúng quy trình kỹ thuật, cần gia cố mẫu test & cấu hình đo** |
| 3.1 | Quá trình thử nghiệm lặp và hiệu chỉnh kỹ thuật qua 3 giai đoạn (Bảng 07) | 8,0 | 7,5 | Thể hiện rõ tư duy kỹ thuật: Phát hiện lỗi $\rightarrow$ Tìm nguyên nhân $\rightarrow$ Khắc phục $\rightarrow$ Đo lại. |
| 3.2 | Đo lường hiệu năng thực tế đối chiếu tiêu chí thiết kế (Bảng 09) | 7,0 | 5,5 | Đạt 10/10 tiêu chí, nhưng máy đo (`i5-12450HX`, 16GB) mạnh hơn máy mục tiêu (`i5 Gen 8`, 8GB). |
| 3.3 | Xây dựng tập dữ liệu, huấn luyện và lượng tử hóa mô hình (Bảng 10) | 5,0 | 4,0 | Lượng tử hóa giảm 89,9% dung lượng tốt; tuy nhiên tập ảnh gốc (224 ảnh, 53 ảnh test) còn mỏng. |
| 3.4 | Đánh giá hiệu quả vận hành & phân tích thống kê khảo sát học sinh trên JASP (Bảng 08, 11, 12) | 5,0 | 4,0 | Dùng McDonald's $\omega$, hồi quy bội, VIF chuẩn mực; thiếu đối chứng xu hướng giảm vi phạm theo thời gian từ log. |
| **4** | **Tính mới, Tính sáng tạo & Tiềm năng tác động** | **20,0** | **18,5** | **Giải quyết trọn vẹn bài toán ngách có giá trị xã hội cao** |
| 4.1 | Tính mới và sáng tạo trong tích hợp hệ thống tại biên ưu tiên ngoại tuyến | 10,0 | 9,0 | Phối hợp AI nhẹ + xử lý ảnh cổ điển + lịch trang phục dân tộc + chống phạt oan trên CPU phổ thông. |
| 4.2 | Hiệu quả kinh tế - xã hội, giáo dục và khả năng nhân rộng (1,35 – 4,85 triệu VNĐ/trạm) | 10,0 | 9,5 | Chi phí cực thấp, giảm 88,5% thời gian quản lý thủ công, tác động tích cực đến ý thức tự giác. |
| **5** | **Trình bày khoa học, Bảng biểu, Hình ảnh & Tài liệu tham khảo** | **15,0** | **13,0** | **Cấu trúc chuẩn mực nhưng mất điểm do lỗi chế bản** |
| 5.1 | Bố cục logic, văn phong khoa học, dung lượng chuẩn quy định (16 trang) | 6,0 | 5,5 | Mạch lạc, chặt chẽ, trung thực khoa học (có mục phân tích sai số & giới hạn Bảng 13). |
| 5.2 | Chất lượng bảng biểu, sơ đồ, hình ảnh minh họa và công thức toán học | 6,0 | 4,5 | **Trừ điểm:** Lỗi ký tự `+¿`/`-¿` ở Bảng 01; cắt mất số thống kê `F` ở Bảng 12; méo tỷ lệ ảnh code Hình 03, 05. |
| 5.3 | Trích dẫn văn bản pháp quy và Tài liệu tham khảo (APA) | 3,0 | 3,0 | Trích dẫn đầy đủ 13 tài liệu trong bài, cập nhật đúng văn bản pháp luật và bài báo gốc; cần sửa 2 lỗi nhỏ ở mục (5), (9). |
| | **TỔNG ĐIỂM TOÀN BÁO CÁO** | **100,0** | **89,0** | *(Quy đổi phần nội dung trước phỏng vấn: **66,8 / 75 điểm**)* |

---

## II. NHẬN XÉT CHI TIẾT CỦA BAN GIÁM KHẢO

### 1. Những ưu điểm nổi bật ("Điểm sáng ăn tiền")

1. **Định vị bài toán thông minh, thoát khỏi lối mòn đề tài cũ:**
   Các đề tài "điểm danh khuôn mặt" thông thường rất dễ bị loại sớm vì thiếu tính mới. Báo cáo này đã vượt qua rào cản đó bằng cách gắn chặt với **3 bài toán đặc thù của trường PTDTNT vùng cao (Lai Châu)**:
   - Kiểm tra đồng thời trang phục truyền thống dân tộc và đồng phục học đường biến thiên theo lịch tuần.
   - Kiến trúc **Edge-first / Offline-first** hoạt động độc lập khi đứt kết nối Internet, tự động đồng bộ bù 3 pha trong 0,26 giây khi có mạng trở lại.
   - Tối ưu chạy mượt trên máy tính văn phòng không cần GPU rời và không tốn chi phí thuê đám mây hằng tháng (chỉ 1.350.000 VNĐ khi tận dụng PC sẵn có).

2. **Điểm cộng lớn về Đạo đức nghiên cứu và Tuân thủ pháp lý:**
   Nhóm thể hiện sự am hiểu và nghiêm túc hiếm có ở cấp phổ thông khi thiết kế hệ thống tuân thủ *Luật Bảo vệ dữ liệu cá nhân số 91/2025/QH15*:
   - Thực hiện quy trình phê duyệt an toàn độc lập và thu thập 213/213 bản đồng thuận của học sinh và cha mẹ/người giám hộ trước khi thu mẫu (Mục 4.1.1).
   - Ảnh minh họa thực tế trên báo cáo (Hình 08, Hình 10) đều được che mờ khuôn mặt và ẩn danh tên học sinh (`Đông N. Q***`).
   - Thiết kế cơ chế kỹ thuật bảo vệ quyền dữ liệu: lưu cục bộ trong mạng LAN, tách khóa bảo mật khỏi mã nguồn (`config.py`), tự động dọn ảnh tạm sau 07 ngày / ảnh vi phạm sau 30 ngày, và xóa vĩnh viễn vector sinh trắc học khi rút đồng thuận (`REVOKED`).

3. **Tư duy Thiết kế Kỹ thuật (Engineering Design) chuẩn mực và trung thực:**
   - Có chuỗi logic khép kín: **Khảo sát khoảng trống (Bảng 01) $\rightarrow$ Chọn kiến trúc (Bảng 02) $\rightarrow$ Đặt chỉ tiêu định lượng (Bảng 03) $\rightarrow$ Thiết kế hệ thống $\rightarrow$ Thử nghiệm lặp 3 vòng & sửa lỗi (Bảng 07) $\rightarrow$ Nghiệm thu 10/10 chỉ tiêu (Bảng 09) $\rightarrow$ Phân tích sai số & giới hạn (Bảng 13)**.
   - Giải pháp kỹ thuật rất "thực chiến": Dùng hàng đợi 01 phần tử trong `AsyncFaceWorker` để không nghẽn luồng thu hình (0 ms chờ I/O), dùng YOLOv8n-Pose cắt vùng thân trên/dưới để loại bỏ nhiễu nền và tự bỏ qua vùng quần khi khuất thân dưới, kết hợp trạng thái **"Cần đối soát"** để giáo viên quyết định cuối cùng thay vì máy tự trừ điểm oan.

4. **Kết nối liên ngành Kỹ thuật phần mềm – Tâm lý học giáo dục:**
   Việc vận dụng lý thuyết Tự quyết (Ryan & Deci, 2020) và Tự điều chỉnh hành vi (Baumeister & Vohs, 2007), kiểm định bằng hồi quy đa biến trên phần mềm JASP ($n = 213$, Adjusted $R^2 = 0,676$) giúp dự án không bị khô cứng mà mang chiều sâu giáo dục rõ rệt.

---

### 2. Danh mục lỗi trình bày & chế bản CẦN SỬA NGAY LẬP TỨC

Đây là những lỗi làm giảm thiện cảm và khiến báo cáo mất từ **2,0 – 3,0 điểm trình bày** một cách đáng tiếc:

| STT | Vị trí trong báo cáo | Mô tả lỗi cụ thể | Hướng dẫn sửa chuẩn xác |
| :-: | :--- | :--- | :--- |
| **01** | **Trang 4 – Bảng 01** *(và đoạn dẫn phía trên)* | **Lỗi font / mã ký tự nghiêm trọng:** Toàn bộ ký hiệu quy ước hiển thị thành **`+¿`** và **`-¿`** (dấu chấm hỏi ngược) ở cả dòng giải thích lẫn 18 ô dữ liệu trong Bảng 01. | Thay bằng ký hiệu Unicode chuẩn không phụ thuộc font lạ, ví dụ: **`+` (Đáp ứng tốt)**, **`±` hoặc `△` (Đáp ứng hạn chế)**, **`×` (Không đáp ứng)**. |
| **02** | **Trang 14 – Bảng 12** *(dòng cuối Kiểm định mô hình)* | **Lỗi tràn ô làm cụt số liệu thống kê:** Giá trị kiểm định $F$ hiển thị là **`F(3,209) = 14`** (bị cắt mất chữ số phía sau do độ rộng cột hẹp). Với $R^2 = 0,681, n = 213, k = 3$, giá trị đúng là $F(3, 209) \approx 148,7$. | Mở rộng độ rộng cột hoặc gộp ô dòng cuối để hiển thị đầy đủ con số chính xác từ JASP (ví dụ: `F(3, 209) = 148,72`). |
| **03** | **Trang 6 (Hình 03) & Trang 7 (Hình 05)** | **Ảnh chụp mã nguồn bị bẹt/méo tỷ lệ:** Ảnh bị kéo dãn ngang, ép dọc làm chữ biến dạng rất khó đọc; Hình 03 còn bị chữ chú thích màu đỏ đè lên dòng code. | Chụp lại màn hình code sạch (tắt gạch chân lỗi chính tả của IDE), giữ nguyên tỷ lệ khung hình (Lock aspect ratio), hoặc trình bày bằng khung mã nguồn (Code block) chữ `Consolas` 8.5–9pt. |
| **04** | **Trang 3, 6, 7, 9** *(Hình 01, 02, 04, 06, 07)* | Sơ đồ xuất từ Draw.io hơi bị nén chiều dọc và cỡ chữ bên trong các khối nhỏ khi in ra khổ A4. | Xuất sơ đồ ở định dạng ảnh độ phân giải cao (300 DPI / SVG), tăng font chữ trong khối lên tối thiểu 10–11pt trước khi xuất và giữ đúng tỷ lệ gốc. |
| **05** | **Trang 3, 7, 15** | **Lỗi khoảng trắng / chế bản nhỏ:** Trang 3: `sinh hoạt tập trung , nhóm` (thừa dấu cách trước dấu phẩy); Trang 7: `(uniform_checker .py)` (thừa dấu cách trước `.py`); Trang 15: `hằng tháng  nhờ` (dấu cách kép). | Dùng `Ctrl + H` trong Word tìm ` ,`, ` .`, và hai dấu cách liên tiếp `  ` để chuẩn hóa toàn văn bản. |
| **06** | **Trang 16 – Mục G** *(Tài liệu tham khảo)* | Mục `(5)` ghi `(2023, Tháng Mười-Một 12)` do công cụ trích dẫn dịch tự động; Mục `(6)` lặp năm `2020`; Mục `(9)` thiếu tên hội nghị công bố (*CVPR*). | Sửa mục `(5)` thành `(2023, ngày 12 tháng 11)` hoặc `(2023)`; bỏ cụm `(Original work published 2020)` ở mục `(6)`; bổ sung *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR), 4510–4520* cho mục `(9)`. |

---

### 3. Phân tích các điểm yếu chuyên môn & Hướng nâng cấp lên 95+/100 điểm

Để không bị Ban Giám khảo cấp Quốc gia bắt bẻ ở phần Thực nghiệm, nhóm nên bổ sung/làm rõ **03 điểm cốt tử** sau:

#### (1) Vá độ vênh giữa "Cấu hình mục tiêu" và "Cấu hình đo thực nghiệm"
- **Hiện trạng:** Bảng 04 (Trang 5) khẳng định hệ thống chạy trên máy văn phòng **Intel Core i5 thế hệ 8, RAM 8 GB**, nhưng toàn bộ phép đo ở Mục 4.2 (Trang 11–12, Bảng 09) lại thực hiện trên máy **Intel Core i5-12450HX, RAM 16 GB** (chip hiệu năng cao mạnh gấp khoảng 2,5–3 lần i5 Gen 8 văn phòng). Dù nhóm đã trung thực tự nêu hạn chế này ở Bảng 13 (mục 04), giám khảo vẫn sẽ đặt dấu hỏi về tính khả thi khi tận dụng máy cũ của trường.
- **Cách nâng cấp:** Thực hiện đo nhanh 15 phút trên đúng 01 máy tính văn phòng cũ của nhà trường (Core i3/i5 thế hệ 7–8, RAM 8 GB) và thêm 1 cột nhỏ hoặc ghi chú thực nghiệm vào Bảng 09 (ví dụ: *Trên PC văn phòng i5-8400/8GB RAM vẫn đạt ~20,5 FPS, độ trễ ~68 ms, CPU ~52%*). Chỉ cần thêm số liệu thật này, sức thuyết phục tăng lên gấp bội.

#### (2) Làm rõ cấu trúc tập dữ liệu trang phục dân tộc và nguyên tắc chống rò rỉ cá thể
- **Hiện trạng:** Bảng 10 (Trang 13) nêu tập dữ liệu gốc có **224 ảnh** (chia 80/20 tương ứng **53 mẫu kiểm định** ở Bảng 09) rồi mới tăng cường dữ liệu (augmentation) trên tập train lên 825 ảnh. Việc chỉ tăng cường trên tập train để tránh data leakage là **rất đúng bài bản**, nhưng báo cáo chưa ghi rõ:
  1. Gồm bao nhiêu lớp (classes) trang phục của các dân tộc nào tại Lai Châu?
  2. Việc chia 80% train / 20% test có tách độc lập theo **học sinh (subject-disjoint)** không? (Nếu các khung hình cắt từ video của cùng một học sinh mặc cùng một bộ trang phục xuất hiện ở cả train và test thì độ chính xác 92,45% sẽ bị thiên lệch).
- **Cách nâng cấp:** Viết rõ thêm 1–2 câu tại Mục 4.3 nêu cụ thể các nhóm lớp phân loại và khẳng định tập kiểm định 53 ảnh được thu trên các học sinh / bối cảnh độc lập không trùng với tập huấn luyện.

#### (3) Kết nối dữ liệu Log khách quan với Khảo sát tâm lý học sinh
- **Hiện trạng:** Biến *"Mức độ tự điều chỉnh hành vi"* (Bảng 12, Trang 14) hiện mới đo qua phiếu khảo sát tự đánh giá (self-report Likert) tại một thời điểm sau trải nghiệm.
- **Cách nâng cấp:** Hệ thống đã ghi nhận **4.075 bản ghi thực tế** qua trạm kiểm soát. Nhóm hãy trích xuất thêm tỷ lệ đi muộn / vi phạm đồng phục theo tiến trình thời gian (ví dụ: *Tuần 1 triển khai tỷ lệ vi phạm là A%, sang Tuần 3–4 giảm xuống còn B%*). Khi dữ liệu log máy tính khách quan khớp với kết quả hồi quy phiếu khảo sát ($R^2 = 0,676$), lập luận khoa học sẽ hoàn hảo.

---

## III. DỰ ĐOÁN CÂU HỎI PHẢN BIỆN CỦA GIÁM KHẢO & GỢI Ý TRẢ LỜI

Khi bước vào vòng chấm Poster / Phỏng vấn (chiếm 25% tổng điểm chung cuộc), Ban Giám khảo thường hỏi xoáy các câu sau:

1. **Câu hỏi 1 (Về AI & Thị giác máy tính):** *"Tại sao nhóm dùng YOLOv8n-Pose kết hợp MobileNetV2 và HSV để kiểm tra đồng phục mà không huấn luyện trực tiếp một mô hình YOLOv8-Cls hoặc YOLOv8-Det duy nhất nhận diện luôn cả áo đồng phục và trang phục dân tộc?"*
   - **Gợi ý trả lời:** Nếu dùng Object Detection trực tiếp cho từng loại áo trên tập dữ liệu nhỏ (224 ảnh gốc), mô hình rất dễ học nhầm bối cảnh nền sân trường và đòi hỏi gán nhãn bounding box lớn tốn CPU mỗi khung hình. Việc dùng `YOLOv8n-Pose` định vị khớp vai – hông – gối giúp **tách chính xác vùng ROI áo/quần không dính nền**, tự động biết khi nào thân dưới bị khuất để bỏ qua kiểm tra quần (tránh báo sai khi đi sát nhau), đồng thời cho phép dùng không gian màu `HSV` siêu nhẹ (không tốn tài nguyên suy luận mạng nơ-ron) vào 4 ngày mặc đồng phục đơn sắc trong tuần, chỉ gọi `MobileNetV2 TFLite` (2,76 MB) vào ngày mặc trang phục dân tộc có hoa văn thổ cẩm phức tạp.

2. **Câu hỏi 2 (Về độ an toàn sinh trắc học):** *"MiniFASNetV2 trên camera RGB thông thường chỉ chặn được giả mạo 2D (ảnh in, màn hình điện thoại). Nếu học sinh dùng ảnh in uốn cong, mặt nạ 3D, hoặc hai anh em sinh đôi học cùng trường thì hệ thống xử lý thế nào?"*
   - **Gợi ý trả lời:** Nhóm đã xác định rõ trong *Ràng buộc kỹ thuật*: để giữ chi phí ở mức 1,35 triệu đồng/trạm tận dụng camera IP sẵn có thay vì camera 3D hồng ngoại đắt tiền, hệ thống tập trung chặn giả mạo 2D phổ biến (đạt 98,0% với bình chọn đa khung 16 frames). Đối với trường hợp hai học sinh có nét mặt rất giống nhau hoặc sinh đôi, mô-đun `face_engine.py` có điều kiện chốt danh tính thứ hai là **khoảng cách an toàn Top-2 thích ứng (`margin >= 0,08` hoặc `0,04`)** — nếu hai vector quá sát nhau làm biên độ chênh lệch thấp, hệ thống không chốt nhầm mà đẩy sang cảnh báo/đối soát kèm ảnh chụp thực tế để cán bộ quản lý xác nhận.

3. **Câu hỏi 3 (Về đồng bộ dữ liệu & mất điện vùng cao):** *"Ở các trường PTDTNT miền núi, mất mạng thường đi kèm mất điện lưới. Khi mất điện đột ngột giữa giờ điểm danh, cơ chế SQLite cục bộ có bị hỏng file database (corrupt) hay mất bản ghi đang chờ trong RAM không?"*
   - **Gợi ý trả lời:** Trong `AsyncFaceWorker`, RAM chỉ giữ tối đa **01 khung hình tức thời** đang suy luận, không tích trữ hàng đợi dài trên RAM. Ngay khi nhận diện xong, bản ghi được ghi thẳng xuống ổ cứng SSD cục bộ bằng cơ chế **SQLite WAL (`Write-Ahead Logging`)** và ảnh minh chứng ghi độc lập thành file `.jpg` trong `offline_proofs`. Chuẩn WAL của SQLite đảm bảo tính toàn vẹn giao dịch (ACID) — khi có điện trở lại, SQLite tự phục hồi từ file `-wal` mà không hỏng CSDL, đồng thời `supervisor.py` tự khởi động lại tiến trình và `server_bridge.py` đẩy bù các bản ghi chưa có cờ hoàn tất.

4. **Câu hỏi 4 (Về thống kê khảo sát JASP):** *"Trong Bảng 12, tại sao nhóm dùng hệ số McDonald's $\omega$ thay vì Cronbach's Alpha truyền thống, và việc không có nhóm đối chứng độc lập ảnh hưởng thế nào đến kết luận?"*
   - **Gợi ý trả lời:** Cronbach's Alpha giả định mọi câu hỏi trong thang đo có hệ số tải bằng nhau (tau-equivalence), trong khi nghiên cứu tâm lý – giáo dục hiện đại khuyến nghị dùng **McDonald's $\omega$** vì phản ánh chính xác hơn độ tin cậy tổng hợp thực tế của thang đo Likert. Về thiết kế nghiên cứu, do học sinh trường PTDTNT sinh hoạt nội trú tập trung cùng một cổng kiểm soát, nếu tách 1 nửa học sinh kiểm tra bằng AI và 1 nửa kiểm tra sổ tay ngay cùng thời điểm sẽ gây nhiễu chéo và thiếu công bằng nề nếp; nhóm đã ghi nhận rõ giới hạn cắt ngang này tại Bảng 13 (mục 06) và đề xuất theo dõi dọc (longitudinal) qua nhiều học kỳ ở giai đoạn phát triển tiếp theo.

---

## IV. CHECKLIST RÀ SOÁT CUỐI CÙNG TRƯỚC KHI IN NỘP HỒ SƠ

- [ ] Sửa toàn bộ lỗi ký tự `+¿` và `-¿` tại **Bảng 01 (Trang 4)**.
- [ ] Sửa lỗi bị cắt con số kiểm định `F(3,209) = 14...` tại **Bảng 12 (Trang 14)**.
- [ ] Thay mới **Hình 03 (Trang 6)** và **Hình 05 (Trang 7)** đúng tỷ lệ gốc, sắc nét, không bị chữ đỏ đè lên code.
- [ ] Chuẩn hóa lỗi thừa khoảng trắng (`uniform_checker .py`, `tập trung ,`, dấu cách kép) và sửa định dạng ngày/hội nghị ở **Tài liệu tham khảo (Trang 16)** mục `(5)`, `(6)`, `(9)`.
- [ ] *(Khuyến nghị cao)* Bổ sung số liệu đo thực tế trên 01 máy tính văn phòng cấu hình thấp (Core i5 Gen 8 / RAM 8 GB) vào **Mục 4.2 / Bảng 09**.
- [ ] *(Khuyến nghị cao)* Bổ sung số liệu giảm tỷ lệ vi phạm theo tuần trích xuất từ 4.075 bản ghi nhật ký vận hành để đối chứng với khảo sát nhận thức học sinh.
