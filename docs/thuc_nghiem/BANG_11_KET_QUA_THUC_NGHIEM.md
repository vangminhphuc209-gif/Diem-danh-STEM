# Bảng 11 – Số liệu đo thực tế (đo ngày 08/12/2026)

Mọi con số dưới đây được tính từ dữ liệu có thật trong dự án hoặc từ các phép đo vừa chạy trên máy phát triển. Máy đo: Intel Core i5-12450HX (12 luồng), RAM 15,7 GB, không dùng GPU (chạy CPU).
Script và file JSON kết quả gốc nằm trong thư mục `docs/thuc_nghiem/`. Muốn đo lại thì chạy:
`backend\venv\Scripts\python.exe docs\thuc_nghiem\bench_core.py`.

| STT | Hạng mục | Tiêu chí | Cỡ mẫu / Số lượt thử | Kết quả đo thực tế | Đánh giá |
|---|---|---|---|---|---|
| 01 | Tốc độ hiển thị luồng giám sát | ≥ 20 FPS | 14.793 khung hình / 36 cửa sổ đo 30 s (18 phút chạy thật tại cổng) | Trung bình **13,7 FPS** (thấp nhất 10,2; cao nhất 17,6) | **Chưa đạt** |
| 02 | Độ trễ suy luận nhận diện khuôn mặt | < 100 ms/khung | 641 khung hình thật 1280×720 từ camera cổng (448 khuôn mặt) | Trung bình **33,9 ms** (p95 50,9 ms; tối đa 100,6 ms); 99,8 % số khung < 100 ms | **Đạt** |
| 03 | Độ trễ chặn luồng camera khi ghi ảnh minh chứng | 0 ms | 120 sự kiện ghi ảnh (240 file ảnh) | Trung bình **7,6 ms** (p95 8,9 ms; tối đa 26,8 ms) | **Đạt một phần** (xem ghi chú) |
| 04 | Mức tiêu thụ tài nguyên | Chạy ổn định trên phần cứng phổ thông | 10 phút chạy liên tục, 600 mẫu đo (1 mẫu/giây), 3.279 khung hình | CPU TB **39,4 %** (đỉnh 64,7 %); RAM TB **700 MB** (đỉnh 754 MB) | **Đạt** (chạy ổn định, không lỗi, RAM không tăng dần) |
| 05 | Độ chính xác định danh khuôn mặt | ≥ 95 % | 682 lượt / 120 học sinh (ảnh đăng ký thật, 6 góc chụp) | **88,1 %** (nhận nhầm: 4 lượt = 0,6 %; bỏ sót: 77 lượt) | **Chưa đạt** (xem ghi chú) |
| 06 | Độ chính xác phân loại đồng phục đơn sắc | ≥ 90 % | 120 cảnh báo vi phạm chọn ngẫu nhiên (trong 556 cảnh báo đồng phục, 12/11–08/12/2026) | **Chưa đo được độ chính xác tổng.** Tỉ lệ báo vi phạm đúng (precision): **57,1 %** (16/28 ảnh chấm được); báo oan **42,9 %** (12/28); **49,2 %** (59/120) cảnh báo không có người trong khung | **Chưa đạt** (xét theo precision) |
| 07 | Độ chính xác phân loại trang phục dân tộc | ≥ 90 % | 46 ảnh kiểm tra tách riêng (43 dân tộc + 3 trang phục khác); đối chiếu thêm 224 ảnh gốc | **97,8 %** (45/46); chuyển *Cần đối soát*: **4,35 %** (2/46); độ trễ TB 27,2 ms/ảnh | **Đạt** (cỡ mẫu nhỏ, xem ghi chú) |
| 08 | Khả năng chặn giả mạo 2D | Ngăn chặn ổn định trên camera IP | 19 lần hệ thống báo giả mạo (12/11–08/12/2026); 4.056 lượt điểm danh có kiểm tra giả mạo (10/09–08/12/2026) | Chặn đúng: **chưa đo được tỉ lệ** (chỉ có 2 lượt tấn công thật bằng màn hình điện thoại, cả 2 bị chặn; không ghi lại các lượt lọt qua); báo nhầm trên người thật: **6/4.055 = 0,15 %** lượt điểm danh | **Chưa kết luận** |
| 09 | Phát hiện che khuất ống kính | Phát hiện và cảnh báo kèm ảnh | 100 lượt che mô phỏng + 641 khung hình thật không bị che | Phát hiện **73 %** (73/100); cảnh báo sau **5,0 giây**; báo động giả **0/641** | **Đạt một phần** |
| 10 | Lưu đệm ngoại tuyến và đồng bộ bù | Đồng bộ bù 100 % bản ghi | 120 bản ghi (kèm ảnh) trong 2 phút ngắt mạng | Lưu đệm **100 %** (120/120); đẩy bù **100 %** trong **75,7 giây**; không mất ảnh nào, không còn file tạm | **Đạt** |

## Cách đo từng mục và các điểm cần nói rõ khi bảo vệ

**01 – FPS.** Lấy toàn bộ dòng `[PERF] 30s: vong lap … fps` trong `edge/data/logs/*.log`. Đây là nhật ký do trạm camera tự ghi khi chạy thật bằng camera IP qua RTSP. Con số đo tốc độ vòng xử lý AI, không đo tốc độ luồng hiển thị trên web (go2rtc). Trong cả 36 cửa sổ đo không có cửa sổ nào đạt 20 FPS.

**02 – Độ trễ.** Tính cho mỗi khung: phát hiện mặt bằng YuNet, căn chỉnh, trích đặc trưng SFace rồi so khớp với 1.309 mẫu đã đăng ký. Đầu vào là 641 ảnh toàn cảnh mà camera cổng đã chụp thật (`edge/data/violations/*/scene_*.jpg`). Riêng khung 100,6 ms là khung duy nhất có độ phân giải 2304×1296.

**03 – Chặn luồng.** Thời gian ghi ảnh xuống đĩa đã chạy ở luồng nền (ThreadPool). 7,6 ms còn lại là thời gian cắt ảnh và đóng dấu chữ ngay trên luồng camera. Như vậy không đúng 0 ms tuyệt đối, nhưng chỉ bằng khoảng 11 % một chu kỳ khung ở 15 FPS (66 ms) nên không làm rớt khung. Đối chiếu: nếu ghi đồng bộ 2 ảnh thì mất 6,2 ms đĩa I/O. Nên viết là "≈ 8 ms, không làm rớt khung", không nên viết "0 ms".

**04 – Tài nguyên.** Chạy liên tục trên khung hình thật các bước: YuNet + SFace, YOLOv8n-pose, phân tích màu đồng phục và phát hiện che khuất. Đây là kịch bản tải nặng vì kiểm tra đồng phục trên mọi khung có mặt. Do nặng hơn khi chạy thật nên tốc độ chỉ đạt 5,45 FPS (khi chạy thật là 13,7 FPS). CPU tính theo % tổng 12 luồng. Trong lúc đo, CPU toàn máy là 83,2 % vì còn các tiến trình khác đang chạy.

**05 – Khuôn mặt.** Dùng phép thử bỏ-một-ảnh (leave-one-out) trên 684 ảnh đăng ký thật của 120 học sinh, giữ nguyên ngưỡng như khi triển khai: cosine ≥ 0,50 và Top1 − Top2 ≥ 0,12. Có 87 trên 771 ảnh không phát hiện được mặt nên bị loại. Kết quả theo từng góc chụp:
chính diện 100/114 (87,7 %), nghiêng 108/111, ngẩng 110/113, cúi 95/112, quay trái 96/115, quay phải 92/117.
Phần bỏ sót chủ yếu nằm ở trạng thái "đang xác minh" (71 lượt): hệ thống không điểm danh nhưng cũng không gán nhầm tên. Phép thử người lạ (bỏ toàn bộ ảnh của học sinh đó khỏi CSDL) cho tỉ lệ gán nhầm tên **3,51 %** (24/684).
*Giới hạn:* đây là độ chính xác **trên từng ảnh đơn**, chưa có cơ chế bỏ phiếu nhiều khung. Khi chạy thật, trạm chỉ điểm danh khi đủ 6 lần nhận đúng (log ghi "du phieu sau 0.9–4.9s"), nên độ chính xác theo từng lượt đi qua cổng sẽ cao hơn nhưng **chưa đo**. Bộ ảnh cũng không phải ảnh chụp đúng ở khoảng cách 2 m nên không ghi "cự ly 2 m".

*Phân tích 77 lượt bỏ sót* (không điểm danh, không gán tên):

| Nguyên nhân | Số lượt | Ứng viên giống nhất là đúng người | Ứng viên giống nhất là người khác |
|---|---|---|---|
| Điểm ≥ 0,50 nhưng chênh lệch Top1 − Top2 < 0,12 → "đang xác minh" | 56 | 39 | 17 |
| Điểm 0,42–0,50, chưa đủ ngưỡng → "đang xác minh" | 15 | 3 | 12 |
| Điểm < 0,42 → báo "người lạ" | 6 | 1 | 5 |
| **Tổng** | **77** | **43** | **34** |

- Trong 77 lượt có 34 lượt mà ứng viên giống nhất là **người khác**. Nếu bỏ luật chênh lệch, 34 lượt này sẽ thành nhận nhầm: tỉ lệ nhầm tăng từ 0,6 % lên khoảng 5,6 %. Như vậy luật này chủ động đổi bỏ sót lấy an toàn.
- Theo góc chụp: quay phải 25, quay trái 18, cúi 15, chính diện 14, nghiêng 3, ngẩng 2. Mặt quay ngang chiếm 43/77 lượt.
- 77 lượt thuộc 44/120 học sinh; có em bị bỏ sót tới 4 ảnh. Đây thường là những em có ảnh đăng ký tối, mờ hoặc nét mặt giống bạn khác.

**06 – Đồng phục đơn sắc.** Không tính được độ chính xác tổng, vì hệ thống không lưu ca mặc đúng. Thay vào đó, tôi đo **tỉ lệ báo vi phạm đúng** (precision) như sau. Chọn ngẫu nhiên 120 trong 556 ảnh cảnh báo đồng phục (seed 2026, script `muc06/tao_mau.py`). Chấm từng ảnh bằng mắt xem người bị khung đỏ đánh dấu có thật sự không mặc trang phục quy định hay không. Quy định Thứ 3/Thứ 5 cho phép mặc áo khoác trường thay áo trắng. Nhãn của từng ảnh nằm trong `muc06/nhan_120.csv`. **Người chấm là AI, cần giáo viên xem lại** trước khi đưa vào báo cáo.

| Nhãn | Số ảnh | Ý nghĩa |
|---|---|---|
| D – Vi phạm thật | 16 | Mặc áo đen, áo xanh, áo thể thao… trong khi quy định là áo trắng / áo cờ đỏ |
| O – Báo oan | 12 | Mặc đúng áo trắng đồng phục hoặc áo khoác trường mà máy vẫn báo sai (máy thường ghi "phát hiện cờ đỏ" hoặc "xanh dương") |
| K1 – Không có người | 59 | Khung chỉ có tường, ghế hoặc ảnh đen. Lỗi bám đối tượng ma (TRACK14, TRACK16, TRACK9…) cứ vài phút lại báo một lần trên khung trống |
| K2 – Không thấy rõ quần áo | 31 | Mặt quá sát camera, người ở mép khung, hoặc báo lỗi quần khi khung không thấy quần |
| K3 – Không phải người thật | 2 | Ảnh trên màn hình điện thoại |

- Precision trên ảnh chấm được = 16/(16 + 12) = **57,1 %**. Tức là cứ 10 cảnh báo có thể kiểm chứng thì khoảng 4 cảnh báo là báo oan.
- Chỉ **13,3 %** (16/120) cảnh báo có căn cứ hình ảnh rõ ràng. Gần một nửa (49,2 %) cảnh báo phát sinh khi không có ai trong khung.
- *Giới hạn:* dữ liệu chủ yếu đến từ các buổi chạy thử trong phòng học, không phải giờ cao điểm ở cổng. Số mẫu chấm được chỉ 28, nên sai số còn lớn.
- *Cần sửa trước khi đo lại:* loại bỏ đối tượng ma (không chấm đồng phục khi không phát hiện được người hoặc mặt trong nhiều khung liên tiếp); không chấm quần khi khung không thấy quần; kiểm tra lại ngưỡng màu, vì áo trắng hay bị nhận thành "cờ đỏ" hoặc "xanh dương".

**07 – Trang phục dân tộc.** Đã cài `ai-edge-litert` 2.4.1 (bộ chạy TFLite) vào venv rồi chạy `uniform_model_v2.tflite` với đúng quy tắc trong `edge/uniform_checker.py`: nhãn `trang_phuc_dan_toc` và độ tin cậy ≥ 0,55 thì cho **OK**; nhãn `other` hoặc độ tin cậy thấp thì chuyển **UNCLEAR**. UNCLEAR là trạng thái "chụp ảnh để người giám sát kiểm tra", chính là trạng thái *Cần đối soát* trong bảng.
- Tập kiểm tra tách riêng (46 ảnh gốc, không dùng để huấn luyện): ảnh dân tộc 43/43 OK. Ảnh trang phục khác: 2/3 chuyển đối soát, **1/3 bị cho qua nhầm** thành dân tộc. Độ chính xác chung 97,8 %.
- Toàn bộ 224 ảnh gốc (có lẫn ảnh đã dùng khi huấn luyện, chỉ để tham khảo): dân tộc 211/211. Trang phục khác (áo Đoàn, áo trắng, khác): 8/13 chuyển đối soát, **5/13 bị cho qua nhầm**.
- *Điểm phải nêu khi bảo vệ:* con số 97,8 % cao chủ yếu vì tập kiểm tra gần như toàn ảnh dân tộc (43/46). Mô hình nhận ra trang phục dân tộc rất tốt, nhưng **hay cho qua nhầm trang phục thường**: chỉ 8/13 ảnh trang phục khác được giữ lại. Lý do là lúc huấn luyện chỉ có 13 ảnh gốc loại "khác". Cần bổ sung ảnh trang phục thường rồi huấn luyện và đo lại.
- Mô hình không bao giờ tự kết luận "SAI" trang phục. Mọi ca không chắc chắn đều chuyển sang đối soát, nên rủi ro quy kết oan thấp.
- Thứ tự xử lý khi chạy thật: hệ thống kiểm tra áo khoác trường bằng màu trước, sau đó mới chạy mô hình. Nếu máy trạm không cài `ai-edge-litert` hoặc `tensorflow` thì trả về NO_MODEL. Lưu ý: hiện `edge/uniform_checker.py` chỉ thử nạp `tflite_runtime` và `tensorflow`, chưa thử `ai_edge_litert`. Vì vậy trạm camera **vẫn chưa dùng được mô hình** dù venv đã có gói này. Cần thêm nhánh nạp `ai_edge_litert` vào mã và thêm gói vào `edge/requirements-station.txt`.

**08 – Giả mạo 2D.** Dự án **chưa có bộ mẫu thử nghiệm giả mạo** (một loạt lượt tấn công có ghi phiếu). Dữ liệu hiện có chỉ là 19 lần hệ thống tự báo giả mạo (12 PHOTO, 7 SCREEN) trong `edge/data/violations/`. Xem từng ảnh bằng mắt cho kết quả như sau (cần người xác nhận lại):
- **2 lượt tấn công thật bị chặn đúng**: đưa màn hình điện thoại có ảnh khuôn mặt ra trước camera.
- **7 lượt người thật bị báo nhầm là giả mạo**, trong đó có ảnh ban đêm khi camera chuyển sang hồng ngoại đen trắng và ca tay che mặt.
- **10 lượt vật không phải mặt** bị nhận là mặt rồi báo giả mạo: logo trường trên tay áo hoặc ngực áo khoác, cặp sách, góc trần, người ở mép khung.

Trong bảng `attendance_logs`: FAILED 7, REAL 3.998, PASSED 51, SKIPPED 31 (không tính). Trong 7 lượt FAILED có 1 lượt là tấn công thật bằng màn hình. 6 lượt còn lại là học sinh thật: 4 lượt mặt thật bị báo nhầm, 2 lượt do logo áo bị nhận nhầm là mặt. Vậy tỉ lệ báo nhầm là 6/(4.056 − 1) = **0,15 %**. Con số này thay cho 0,07 % (3/4.044) của lần đo trước, vì CSDL đã có thêm lượt mới.
Không tính được tỉ lệ chặn đúng vì hệ thống chỉ lưu những lần báo giả mạo, không ghi lại những lần tấn công lọt qua. Cần làm buổi thử có kịch bản: khoảng 100 lượt tấn công (ảnh in, điện thoại, máy tính bảng) và 100 lượt mặt thật, có phiếu ghi và video gốc.

**09 – Che khuất.** Lấy 100 ảnh thật làm nền. Mỗi lượt cho chạy 10 giây bình thường rồi che 20 giây ở 12 FPS với đồng hồ mô phỏng. Kết quả theo từng kiểu che: tay hoặc vật tối 22/25, giấy trắng 24/25, che 85 % khung 23/25, **làm mờ (băng dính mờ) chỉ 4/25**. Kiểu che làm mờ là điểm yếu cần nêu.

**10 – Ngoại tuyến.** Chạy đúng mã `edge/server_bridge.py` với máy chủ giả lập trên máy. Hàng đợi được trỏ sang thư mục tạm nên không đụng vào dữ liệu thật. 75,7 giây là tổng của hai khoảng: chờ nhịp heartbeat phát hiện có mạng lại (giãn cách tối đa 90 giây khi đang mất mạng) và thời gian đẩy theo lô 30 bản ghi mỗi chu kỳ. File JSON ghi `ban_ghi_luu_dem: 20` vì script đếm hàng đợi khi các luồng gửi vẫn đang chờ hết thời gian chờ (timeout). Cả 120 bản ghi đều được ghi vào hàng đợi, vì máy chủ tắt suốt thời gian đó và chỉ nhận được qua đường đẩy bù.

## Đoạn nhận xét gợi ý (viết theo số liệu thật)

> Kết quả thực nghiệm cho thấy hệ thống EduSAMS đáp ứng 4/10 tiêu chí: độ trễ suy luận, mức tiêu thụ tài nguyên, phân loại trang phục dân tộc (97,8 % trên tập kiểm tra tách riêng), lưu đệm ngoại tuyến và đồng bộ bù. Hai tiêu chí đạt một phần là chặn luồng khi ghi ảnh và phát hiện che khuất. Trong 18 phút chạy thực tế tại cổng, vòng xử lý duy trì trung bình 13,7 FPS. Độ trễ suy luận trung bình là 33,9 ms/khung (p95 50,9 ms) và CPU chiếm trung bình 39,4 % trong kịch bản tải nặng, cho thấy hệ thống vẫn còn dư địa tài nguyên trên phần cứng phổ thông. Độ chính xác định danh trên từng ảnh đơn đạt 88,1 % với tỉ lệ nhận nhầm chỉ 0,6 %. Các trường hợp chưa chắc chắn được chuyển sang trạng thái "đang xác minh" thay vì gán nhầm tên. Hệ thống không báo động giả che khuất trên 641 khung hình thật, phát hiện 73 % lượt che mô phỏng và lưu đệm, đồng bộ bù đủ 120/120 bản ghi sau khi khôi phục mạng. Phân loại đồng phục đơn sắc mới đạt tỉ lệ báo vi phạm đúng 57,1 % (16/28 ảnh chấm được), cần loại bỏ cảnh báo trên khung hình không có người và hiệu chỉnh ngưỡng màu. Các tiêu chí FPS ≥ 20, độ chính xác khuôn mặt ≥ 95 %, chống giả mạo 2D và khả năng loại trừ trang phục thường của mô hình dân tộc cần được tối ưu và đo bổ sung bằng bộ mẫu có gán nhãn.
