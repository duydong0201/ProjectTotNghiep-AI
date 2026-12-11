# ĐỀ CƯƠNG MỤC LỤC ĐỒ ÁN TỐT NGHIỆP

**Tên đề tài làm việc:** Xây dựng game bóng chuyền 2D tích hợp bot AI học từ hành vi người chơi

**Quy mô dự kiến:** 80–100 trang nội dung chính, chưa tính phụ lục nếu quy định của Học viện cho phép.

**Mức phân cấp:** Tối đa ba cấp, tương ứng Heading 1, Heading 2 và Heading 3 trong Microsoft Word.

**Mục đích của tài liệu:** Làm nguồn chuẩn để xây dựng mục lục tự động trong Word, phân công nội dung cần viết, truy ngược bằng chứng trong mã nguồn và tránh trình bày các phần đang phát triển như chức năng đã hoàn thành.

**Lưu ý khi chuyển sang Word:** Không nhập số trang bằng tay. Áp dụng Heading 1–3, chèn Caption cho hình/bảng, sau đó dùng References → Table of Contents, Insert Table of Figures và Insert Table of Tables.

# NGUYÊN TẮC PHẠM VI VÀ TRẠNG THÁI

## Nguồn sự thật của báo cáo

| Phân hệ | Nguồn dùng để viết | Trạng thái cần ghi trong báo cáo |
|---|---|---|
| Gameplay và mô phỏng native | `ProjectTotNghiep/main` làm nền tảng; phần tích hợp AI mới nhất trong workspace | Đã triển khai; một số thay đổi AI/bot profile chưa hợp nhất |
| Giao diện và trình bày | `ProjectTotNghiep/origin/Unity`, mốc đã khảo sát `3cdb1d3` | Nhánh Unity độc lập, chưa được mô tả như đã merge vào `main` |
| AI/ML | `ProjectTotNghiep-AI/develop` và thay đổi hiện tại trong workspace | Pipeline chính đã triển khai; các hướng Elo/Arena chưa hoàn thành |
| Backend thu thập log | `ServerGame/main`, mốc đã khảo sát `ee5b522` | Server đã có; chưa tìm thấy uploader tương thích trong game/Unity |

## Quy ước trạng thái

- **Đã triển khai:** Có mã nguồn và bằng chứng kiểm thử hoặc kết quả thực nghiệm phù hợp.
- **Đã triển khai trong workspace:** Có mã nguồn và kiểm thử cục bộ nhưng chưa hợp nhất vào nhánh chính.
- **Chưa tích hợp:** Hai đầu của luồng đã có một phần nhưng chưa có đường kết nối hoàn chỉnh trong các repo.
- **Hướng phát triển:** Có kế hoạch hoặc thiết kế, chưa được trình bày như kết quả của hệ thống hiện tại.
- **Cần kiểm chứng:** Có công cụ hoặc hướng dẫn kiểm thử nhưng chưa có kết quả chạy được lưu làm bằng chứng.

## Các bất biến phải giữ khi viết

- Model `selfplay_expert_v10` vòng 2 là baseline đang dùng và không bị sửa bởi hệ bot profile.
- PR 1 bot profile đã hoàn thành trong workspace nhưng chưa hợp nhất.
- Arena, Elo, thống kê phong cách và UI chọn độ khó chưa hoàn thành.
- Số liệu chốt cho model v10 vòng 2 là **98/100 trận thắng**, **80,3% số điểm**, tỷ số điểm **1381–338**.
- Không sử dụng dòng `100/100` trong `reports/results/RESULT.md` vì mâu thuẫn với README và báo cáo thực nghiệm chi tiết.
- Backend hiện nhận log PvE 7 cột; pipeline AI hiện dùng schema v1 nhiều trường trạng thái. Hai định dạng chưa được xem là một pipeline dữ liệu thống nhất.
- `Assets/NetworkClient.cs` trên nhánh Unity dùng một luồng nhận packet khác; không được coi là uploader tương thích với giao thức log của `ServerGame`.

# CÂY MỤC LỤC ĐỀ XUẤT

# BẢN CAM ĐOAN

# LỜI CẢM ƠN

# MỤC LỤC

# DANH MỤC THUẬT NGỮ VÀ CHỮ VIẾT TẮT

# DANH MỤC HÌNH ẢNH

# DANH MỤC BẢNG BIỂU

# MỞ ĐẦU

## 1. Lý do chọn đề tài

## 2. Mục tiêu và câu hỏi nghiên cứu

### 2.1. Mục tiêu tổng quát

### 2.2. Mục tiêu cụ thể

### 2.3. Câu hỏi nghiên cứu

## 3. Đối tượng, phạm vi và giới hạn

### 3.1. Đối tượng nghiên cứu

### 3.2. Phạm vi chức năng

### 3.3. Giới hạn của đề tài

## 4. Phương pháp thực hiện và đánh giá

### 4.1. Phương pháp phát triển phần mềm

### 4.2. Phương pháp xây dựng bot AI

### 4.3. Phương pháp kiểm thử và thực nghiệm

## 5. Đóng góp chính của đồ án

## 6. Bố cục báo cáo

# CHƯƠNG 1. TỔNG QUAN ĐỀ TÀI VÀ BÀI TOÁN

## 1.1. Tổng quan game bóng chuyền 2D

### 1.1.1. Đặc trưng của game bóng chuyền 2D

### 1.1.2. Luật thi đấu được mô phỏng

### 1.1.3. Các hành động và trạng thái chính

## 1.2. Khảo sát bot dựa trên luật

### 1.2.1. Nguyên lý hoạt động của bot luật

### 1.2.2. Ưu điểm của bot luật

### 1.2.3. Hạn chế về tính đa dạng và khả năng thích ứng

## 1.3. Bài toán bot học hành vi người chơi

### 1.3.1. Đầu vào trạng thái game

### 1.3.2. Đầu ra hành động của bot

### 1.3.3. Yêu cầu an toàn và tính chơi được trong game

## 1.4. Nhu cầu thu thập tập trung dữ liệu trận đấu

### 1.4.1. Vai trò của dữ liệu hành vi

### 1.4.2. Yêu cầu lưu bản gốc và truy vết trận đấu

### 1.4.3. Yêu cầu hoạt động liên tục và chịu lỗi tạm thời

## 1.5. Mục tiêu hệ thống

### 1.5.1. Yêu cầu chức năng

### 1.5.2. Yêu cầu phi chức năng

### 1.5.3. Tiêu chí đánh giá thành công

## 1.6. Phạm vi tổng thể của hệ thống

### 1.6.1. Gameplay và mô phỏng native

### 1.6.2. Giao diện Unity

### 1.6.3. Pipeline AI/ML

### 1.6.4. Backend thu thập và lưu trữ dữ liệu

## 1.7. Kết luận chương

# CHƯƠNG 2. CƠ SỞ LÝ THUYẾT VÀ CÔNG NGHỆ

## 2.1. Kiến trúc Entity–Component–System

### 2.1.1. Entity, Component và System

### 2.1.2. Tổ chức trạng thái và intent trong game

### 2.1.3. Vòng mô phỏng theo frame

## 2.2. Mô phỏng vật lý và luật bóng chuyền

### 2.2.1. Quỹ đạo tuyến tính và parabol

### 2.2.2. Va chạm với nhân vật, sân và lưới

### 2.2.3. Luật chạm bóng, giao bóng và tính điểm

## 2.3. Học bắt chước Behavior Cloning

### 2.3.1. Khái niệm và quy trình

### 2.3.2. Dữ liệu trạng thái–hành động

### 2.3.3. Ưu điểm và hạn chế trong game

## 2.4. Random Forest cho phân loại hành động

### 2.4.1. Cây quyết định

### 2.4.2. Cơ chế tập hợp của Random Forest

### 2.4.3. Lý do lựa chọn Random Forest

## 2.5. DAgger và chuyên gia quy tắc

### 2.5.1. Sai lệch phân phối trong Behavior Cloning

### 2.5.2. Thu thập dữ liệu bằng chuyên gia

### 2.5.3. Vòng tự học và xác nhận model

## 2.6. Thiết kế dữ liệu và đặc trưng

### 2.6.1. Chuẩn hóa góc nhìn qua lưới

### 2.6.2. Đặc trưng vị trí, quỹ đạo và trạng thái trận

### 2.6.3. Rò rỉ nhãn và ghép nhãn theo thời gian

## 2.7. Chia dữ liệu và phương pháp đánh giá

### 2.7.1. Chia theo trận và người chơi

### 2.7.2. Macro-F1 và confusion matrix

### 2.7.3. Đánh giá policy và đánh giá trong game

## 2.8. Kiến trúc client–server và giao thức TCP

### 2.8.1. Socket TCP và luồng byte

### 2.8.2. Giao thức length-prefixed

### 2.8.3. Xử lý nhiều kết nối bằng thread pool

## 2.9. Lưu trữ và tính nhất quán dữ liệu

### 2.9.1. CSV làm bản gốc và bản sao dự phòng

### 2.9.2. Cơ sở dữ liệu quan hệ và khóa ngoại

### 2.9.3. Transaction, batch insert và rollback

### 2.9.4. Idempotency, chống trùng và retry

## 2.10. Công nghệ sử dụng

### 2.10.1. C++ và Axmol Engine

### 2.10.2. Unity 6 và C#

### 2.10.3. Python, pandas và scikit-learn

### 2.10.4. Java 17, Maven và OpenCSV

### 2.10.5. MySQL và systemd trên Linux VPS

## 2.11. Kết luận chương

# CHƯƠNG 3. PHÂN TÍCH VÀ THIẾT KẾ HỆ THỐNG

## 3.1. Phân tích tác nhân

### 3.1.1. Người chơi

### 3.1.2. Bot AI

### 3.1.3. Người vận hành backend

### 3.1.4. Pipeline huấn luyện

## 3.2. Phân tích ca sử dụng

### 3.2.1. Chơi trận người–bot

### 3.2.2. Ghi và gửi log trận đấu

### 3.2.3. Huấn luyện và tích hợp model

### 3.2.4. Chạy đánh giá bot tự động

### 3.2.5. Vận hành và phục hồi dữ liệu backend

## 3.3. Kiến trúc tổng thể

### 3.3.1. Native simulation

### 3.3.2. Unity presentation

### 3.3.3. AI training pipeline

### 3.3.4. Backend thu thập dữ liệu

### 3.3.5. Ranh giới và luồng dữ liệu giữa các phân hệ

## 3.4. Thiết kế gameplay native

### 3.4.1. ComponentStorage và IntentStorage

### 3.4.2. Thứ tự cập nhật các system

### 3.4.3. Quản lý rally, điểm số và trạng thái bóng

## 3.5. Thiết kế bot lai

### 3.5.1. Luật di chuyển nền

### 3.5.2. Model lựa chọn hành động

### 3.5.3. Vật lý lựa chọn thời điểm nhảy

### 3.5.4. Luật chặn hành động không an toàn

## 3.6. Thiết kế dữ liệu AI

### 3.6.1. Schema log v1

### 3.6.2. Bộ 21 đặc trưng

### 3.6.3. Nhãn hành động và label shift

### 3.6.4. Nguồn gốc dữ liệu và mã trận

## 3.7. Thiết kế pipeline AI/ML

### 3.7.1. Đọc và tiền xử lý dữ liệu

### 3.7.2. Chia tập và huấn luyện

### 3.7.3. Đánh giá offline và trong game

### 3.7.4. Xuất model sang C++ và golden test

## 3.8. Thiết kế tích hợp Unity

### 3.8.1. Native ABI

### 3.8.2. Snapshot schema và giải mã dữ liệu

### 3.8.3. SimulationDataTable

### 3.8.4. Adapter từ mô phỏng sang trình bày

## 3.9. Thiết kế Backend ServerGame

### 3.9.1. Giao thức gửi match_id và payload CSV

### 3.9.2. Giới hạn match_id và kích thước payload

### 3.9.3. Luồng lưu CSV trước khi import

### 3.9.4. Mô hình dữ liệu matches và match_events

### 3.9.5. Chống nhập trùng và bảo đảm idempotency

### 3.9.6. Batch insert và transaction

### 3.9.7. Phản hồi của server

### 3.9.8. Job nhập lại khi MySQL tạm thời lỗi

## 3.10. Thiết kế triển khai backend

### 3.10.1. Cấu hình ngoài JAR

### 3.10.2. Đóng gói và triển khai trên VPS

### 3.10.3. Khởi động lại bằng systemd

## 3.11. Phân tích khoảng cách tích hợp dữ liệu

### 3.11.1. Log PvE 7 cột của backend

### 3.11.2. Schema v1 của pipeline AI

### 3.11.3. Các trường cần bổ sung để huấn luyện trực tiếp

### 3.11.4. Trạng thái uploader game–backend

## 3.12. Kết luận chương

# CHƯƠNG 4. CÀI ĐẶT VÀ TÍCH HỢP

## 4.1. Môi trường phát triển và cấu trúc mã nguồn

### 4.1.1. Repo ProjectTotNghiep

### 4.1.2. Repo ProjectTotNghiep-AI

### 4.1.3. Repo ServerGame

### 4.1.4. Công cụ build và môi trường chạy

## 4.2. Cài đặt gameplay native

### 4.2.1. Khởi tạo ECS và trạng thái trận

### 4.2.2. Xử lý input và intent

### 4.2.3. Cập nhật quỹ đạo và va chạm

### 4.2.4. Luật tính điểm và reset rally

## 4.3. Cài đặt DatasetLogger

### 4.3.1. Vị trí ghi log trong frame loop

### 4.3.2. Định dạng CSV và match_id

### 4.3.3. Phân loại nguồn điều khiển

## 4.4. Cài đặt pipeline AI/ML

### 4.4.1. Feature engineering

### 4.4.2. Ghép nhãn lùi một frame

### 4.4.3. Huấn luyện Random Forest

### 4.4.4. Đánh giá và ghi nhận thí nghiệm

### 4.4.5. Xuất header C++

## 4.5. Tích hợp model v10 vòng 2

### 4.5.1. Model và bộ đặc trưng

### 4.5.2. Golden test

### 4.5.3. Luật chặn và fallback

### 4.5.4. Bảo vệ baseline khỏi thay đổi ngoài ý muốn

## 4.6. Cài đặt MatchRunner và vòng tự học

### 4.6.1. Mô phỏng headless

### 4.6.2. Chuyên gia quy tắc

### 4.6.3. Chu trình train–export–build–evaluate

### 4.6.4. Xác nhận model trên bộ seed mới

## 4.7. Cài đặt giao diện Unity

### 4.7.1. SpikeNativeBridge và snapshot

### 4.7.2. SimulationDataTable

### 4.7.3. Điều khiển cảm ứng và chọn cường độ đập

### 4.7.4. Animation nhân vật

### 4.7.5. Camera và bố cục sân

### 4.7.6. HUD, âm thanh và hiệu ứng phản hồi

## 4.8. Cài đặt Backend ServerGame

### 4.8.1. SocketServer và thread pool

### 4.8.2. ClientHandler và giao thức length-prefixed

### 4.8.3. CsvLogWriter

### 4.8.4. DbImporter và batch 500 dòng

### 4.8.5. DuplicateMatchException và rollback

### 4.8.6. PendingImportJob

### 4.8.7. Cấu hình application.properties

### 4.8.8. Maven Assembly và JAR kèm dependency

### 4.8.9. Schema MySQL

### 4.8.10. Dịch vụ systemd trên Linux VPS

## 4.9. Cài đặt runtime bot profile

### 4.9.1. Cấu trúc BotProfile

### 4.9.2. Phản xạ, chu kỳ quyết định và sai số mục tiêu

### 4.9.3. Phong cách cân bằng, tấn công và phòng thủ

### 4.9.4. Chế độ expert_original bảo toàn v10

## 4.10. Trạng thái tích hợp game–backend

### 4.10.1. Thành phần backend đã hoàn thành

### 4.10.2. Thành phần uploader còn thiếu

### 4.10.3. Khác biệt schema cần xử lý

## 4.11. Kết luận chương

# CHƯƠNG 5. KIỂM THỬ VÀ ĐÁNH GIÁ

## 5.1. Chiến lược kiểm thử nhiều tầng

### 5.1.1. Kiểm thử đơn vị

### 5.1.2. Kiểm thử tích hợp

### 5.1.3. Kiểm thử hồi quy

### 5.1.4. Thực nghiệm end-to-end

## 5.2. Kiểm thử pipeline AI và C++

### 5.2.1. Kiểm thử Python

### 5.2.2. Kiểm thử bot profile và runtime

### 5.2.3. Golden test Python–C++

### 5.2.4. Kiểm tra hash và hồi quy model v10

## 5.3. Kiểm thử giao diện Unity

### 5.3.1. Kiểm thử snapshot và data table

### 5.3.2. Kiểm thử input và action mapping

### 5.3.3. Kiểm thử animation và camera

### 5.3.4. Kiểm thử phản hồi bóng, âm thanh và VFX

## 5.4. Kiểm thử Backend ServerGame

### 5.4.1. Gửi một trận hợp lệ

### 5.4.2. match_id hoặc payload không hợp lệ

### 5.4.3. Gửi trùng trận

### 5.4.4. Hai kết nối đồng thời cùng match_id

### 5.4.5. MySQL tạm ngừng và OK_CSV_ONLY

### 5.4.6. Job nhập lại file chưa có trong cơ sở dữ liệu

### 5.4.7. Đối chiếu số dòng CSV và match_events

### 5.4.8. Kiểm thử 20 kết nối đồng thời

## 5.5. Đánh giá offline của model

### 5.5.1. Thiết lập dữ liệu và cách chia tập

### 5.5.2. Macro-F1 và confusion matrix

### 5.5.3. Đánh giá theo policy trong game

## 5.6. Đánh giá bot trong game

### 5.6.1. Thiết lập MatchRunner và seed

### 5.6.2. Bot luật đối đầu bot ML

### 5.6.3. Khả năng tái lập kết quả

## 5.7. Kết quả model v10 vòng 2

### 5.7.1. Tỷ lệ thắng và tỷ lệ điểm

### 5.7.2. Chuỗi Set–Jump–Spike

### 5.7.3. Bump cứu bóng và hành vi đập nhanh

### 5.7.4. Nguyên nhân ghi điểm và mất điểm

## 5.8. Các kết quả âm và bài học thực nghiệm

### 5.8.1. Self-imitation không cải thiện

### 5.8.2. Train thêm không giải quyết lỗi policy

### 5.8.3. Đánh đổi giữa sức mạnh và độ đa dạng

## 5.9. Hạn chế và nguy cơ ảnh hưởng độ tin cậy

### 5.9.1. Dữ liệu người thật còn ít

### 5.9.2. Chưa đánh giá đầy đủ người–bot

### 5.9.3. Chưa tích hợp uploader game–backend

### 5.9.4. Backend và AI chưa dùng chung schema

### 5.9.5. TCP chưa có TLS hoặc xác thực

### 5.9.6. Dịch vụ systemd hiện chạy bằng root

### 5.9.7. Bot profile chưa được xếp hạng bằng Arena và Elo

## 5.10. Kết luận chương

# CHƯƠNG 6. KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN

## 6.1. Kết quả đạt được

### 6.1.1. Gameplay và mô phỏng native

### 6.1.2. Giao diện Unity

### 6.1.3. Pipeline AI/ML

### 6.1.4. Backend thu thập dữ liệu

## 6.2. Mức độ đáp ứng mục tiêu đề tài

### 6.2.1. Mục tiêu đã đạt

### 6.2.2. Mục tiêu đạt một phần

### 6.2.3. Mục tiêu chưa hoàn thành

## 6.3. Hoàn thiện pipeline dữ liệu trực tuyến

### 6.3.1. Xây dựng uploader game–backend

### 6.3.2. Đồng bộ backend với schema v1

### 6.3.3. Kiểm tra và quản trị phiên bản schema

## 6.4. Tăng cường an toàn và vận hành backend

### 6.4.1. TLS, xác thực và phân quyền

### 6.4.2. Chạy service bằng tài khoản giới hạn

### 6.4.3. Theo dõi, backup và quản lý dung lượng

## 6.5. Hệ bot nhiều cấp độ và phong cách

### 6.5.1. Arena đối kháng

### 6.5.2. Xếp hạng Elo

### 6.5.3. Thống kê phong cách chơi

### 6.5.4. Giao diện chọn độ khó

## 6.6. Cá nhân hóa và đánh giá với người chơi

### 6.6.1. Bot theo hồ sơ người chơi

### 6.6.2. Khảo sát độ giống người và trải nghiệm

### 6.6.3. Độ khó thích ứng

## 6.7. Các hướng nghiên cứu tiếp theo

### 6.7.1. Reinforcement Learning

### 6.7.2. Model chuỗi và học thời điểm hành động

### 6.7.3. Hoàn thiện phát hành đa nền tảng

# TÀI LIỆU THAM KHẢO

# PHỤ LỤC

## Phụ lục A. Schema dữ liệu và bộ 21 đặc trưng AI

## Phụ lục B. Cấu hình model selfplay_expert_v10 vòng 2

## Phụ lục C. Native ABI và snapshot contract

## Phụ lục D. Giao thức TCP của Backend ServerGame

## Phụ lục E. DDL MySQL và cấu hình systemd

## Phụ lục F. Lệnh build, chạy và tái lập kiểm thử

## Phụ lục G. Bộ test và biểu mẫu khảo sát người chơi

## Phụ lục H. Đạo đức, quyền riêng tư dữ liệu và trách nhiệm nghề nghiệp

# BẢN ĐỒ NỘI DUNG VÀ NGUỒN BẰNG CHỨNG

## Mở đầu và Chương 1

| Nội dung cần viết | Nguồn chính | Hình/bảng đề xuất | Trạng thái/lưu ý |
|---|---|---|---|
| Bối cảnh game và mục tiêu bot học hành vi | `ProjectTotNghiep-AI/README.md`, `PLAN.md` | Sơ đồ vấn đề bot luật → bot học hành vi | Đã có tài liệu |
| Luật và đối tượng trong game | `ProjectTotNghiep/Source/Config`, `Source/System/GameRuleEvaluationSystem.cpp` | Bảng luật tính điểm và ba chạm | Đã triển khai |
| Phạm vi bốn phân hệ | Cấu trúc của ba repo | Sơ đồ ngữ cảnh hệ thống | Cần vẽ mới |
| Nhu cầu thu thập dữ liệu | `ServerGame/README.md`, `ProjectTotNghiep-AI/docs/data_contract.md` | Sơ đồ vòng đời log trận | Backend và AI chưa đồng bộ schema |

## Chương 2

| Nội dung cần viết | Nguồn chính | Hình/bảng đề xuất | Trạng thái/lưu ý |
|---|---|---|---|
| ECS và frame loop | `ProjectTotNghiep/Source/ECSCore`, `Source/System/MainScene.cpp` | Sơ đồ Entity–Component–System | Đã triển khai |
| Behavior Cloning và Random Forest | `docs/decisions/adr-001-behavior-cloning.md`, `adr-002-custom-cpp-exporter.md` | Sơ đồ supervised learning | Đã chốt quyết định |
| DAgger và chuyên gia | `adr-014-self-imitation-selfplay.md`, `adr-015-scoring-expert-dagger.md` | Sơ đồ vòng tự học | Đã triển khai phần chính |
| Chia và đánh giá dữ liệu | `adr-004-data-split-strategy.md`, `evaluate.py`, `eval_policy.py` | Bảng phương pháp single/k-fold/LOPO | Đã triển khai |
| TCP, transaction và idempotency | `ServerGame/src/main/java`, `deploy/schema.sql` | Sơ đồ transaction và retry | Đã triển khai phía server |
| Công nghệ | README và manifest của ba repo | Bảng công nghệ–vai trò–phiên bản | Cần chuẩn hóa trích dẫn chính thức |

## Chương 3

| Nội dung cần viết | Nguồn chính | Hình/bảng đề xuất | Trạng thái/lưu ý |
|---|---|---|---|
| Kiến trúc bốn phân hệ | Ba repo và `docs/integration.md` | Sơ đồ kiến trúc tổng thể | Phải thể hiện các ranh giới chưa tích hợp |
| Vòng xử lý gameplay | `MainScene.cpp`, `GenerateIntent.cpp`, các System | Sequence diagram một frame | Đã triển khai |
| Bot lai | `AIInputSystem.cpp`, ADR-012/013 | Sơ đồ model + vật lý + luật chặn | Đã triển khai |
| Schema và 21 feature | `schema/feature_spec.v1.json`, `features.py`, `MlFeaturesV1.cpp` | Bảng đặc trưng theo nhóm | Đã triển khai |
| Unity native bridge | `origin/Unity:Assets/Scripts/Native`, `Assets/Table` | Data-flow native snapshot → view | Nhánh độc lập |
| Giao thức backend | `ClientHandler.java`, `README.md` | Biểu đồ packet byte-level | Đã triển khai phía server |
| CSDL backend | `deploy/schema.sql`, `DbImporter.java` | ERD `matches`–`match_events` | Đã triển khai |
| Khoảng cách schema | `ServerGame/README.md` so với `feature_spec.v1.json` | Bảng đối chiếu bắt buộc | Chưa tích hợp |

## Chương 4

| Nội dung cần viết | Nguồn chính | Hình/bảng đề xuất | Trạng thái/lưu ý |
|---|---|---|---|
| Gameplay và logger | `ProjectTotNghiep/Source` | Sơ đồ lớp rút gọn và ảnh gameplay | Đã triển khai |
| Pipeline AI | `src/spike_ai`, `configs/selfplay_expert_v10.yaml` | Sơ đồ pipeline và bảng cấu hình | Đã triển khai |
| Model v10 | Header generated, README, báo cáo tiến độ 3 | Sơ đồ quyết định runtime | Giữ nguyên artifact |
| MatchRunner | `Headless/MatchRunner.cpp`, `selfplay.py` | Sơ đồ headless evaluation | Đã triển khai |
| Unity presentation | `origin/Unity:Assets` | Ảnh HUD, điều khiển, animation, camera | Cần chụp màn hình bản chạy |
| Backend Java | `ServerGame/src/main/java` | Sơ đồ class và flow xử lý client | Đã triển khai |
| Deploy backend | `pom.xml`, `deploy/pve-log-server.service` | Sơ đồ triển khai VPS | Đã có cấu hình; cần bằng chứng vận hành nếu đưa kết quả |
| Bot profile | `Source/AI/BotProfile.h`, `ProfileTiming.h` | Bảng sáu profile | Đã triển khai trong workspace |

## Chương 5

| Nội dung cần viết | Nguồn chính | Hình/bảng đề xuất | Trạng thái/lưu ý |
|---|---|---|---|
| Python/C++ test | `tests/`, `ProjectTotNghiep/Tests` | Bảng test suite và kết quả | Kết quả gần nhất: 163 Python test; 10 C++ test case |
| Golden và baseline | CMake target `V10BaselineRunner`, header v10 | Bảng hash và replay baseline | Đã kiểm chứng trong workspace |
| Unity acceptance | `origin/Unity:Assets/Editor/*AcceptanceTests.cs` | Ma trận test theo chức năng | Có test; cần ghi đúng kết quả thực chạy |
| Backend functional test | `test-client/SendLogTestClient.java` | Bảng request–response | Có công cụ; chưa coi là kết quả đã lưu |
| Backend load test | `test-client/ConcurrentLoadTest.java` | Bảng số client–thành công–thời gian | Có công cụ; không khẳng định đã pass 20 client |
| Kết quả model v10 | `README.md`, `reports/BAO-CAO-TIEN-DO-3.md` | Bảng 98/100, biểu đồ điểm và hành động | Dùng 98/100 và 80,3% |
| Kết quả âm | ADR-015 và `reports/experiments.md` | Bảng thử nghiệm–kết quả–bài học | Đã ghi nhận |
| Hạn chế | Ba repo và các khoảng cách tích hợp | Bảng hạn chế–tác động–hướng xử lý | Viết trung thực, không suy diễn |

## Chương 6 và phụ lục

| Nội dung cần viết | Nguồn chính | Hình/bảng đề xuất | Trạng thái/lưu ý |
|---|---|---|---|
| Bot đa cấp độ/phong cách/Elo | `docs/plans/active/2026-11-07-he-bot-da-cap-do-phong-cach-elo.md` | Roadmap PR 1–4 | PR 1 xong trong workspace; PR 2–4 chưa làm |
| Hoàn thiện backend | README backend và phân tích khoảng cách schema | Roadmap uploader + schema v1 + bảo mật | Hướng phát triển |
| Quyền riêng tư và trách nhiệm | Data contract, cấu hình player ID, backend | Bảng rủi ro và biện pháp | Cần viết mới |
| Khả năng tái lập | README, workflow, config, scripts | Checklist lệnh tái lập | Đã có phần lớn công cụ |

# CÁC INTERFACE PHẢI MÔ TẢ CHÍNH XÁC

## Native ABI giữa Unity và C++

- Ghi đúng API version và snapshot version từ schema trên nhánh Unity.
- Phân biệt dữ liệu native simulation với dữ liệu presentation do Unity tự tạo.
- Mô tả snapshot được kiểm tra rồi commit nguyên tử vào `SimulationDataTable`.
- Không coi `origin/Unity` là nội dung đã merge vào `ProjectTotNghiep/main`.

## DatasetLogger giữa game và AI

- Dòng log được ghi sau khi một phần trạng thái đã bị hành động thay đổi.
- Pipeline bù bằng `label_shift: 1`; đây là quyết định chống rò rỉ nhãn, không phải tùy chọn trình bày.
- Thứ tự feature trong Python phải khớp C++.
- Việc thay schema phải được mô tả đồng thời ở game, schema và pipeline AI.

## Giao thức Backend ServerGame

| Thứ tự | Trường | Định dạng |
|---:|---|---|
| 1 | Độ dài `match_id` | 4 byte `int`, big-endian |
| 2 | `match_id` | UTF-8, tối đa 64 byte |
| 3 | Độ dài payload | 4 byte `int`, big-endian |
| 4 | Payload | Toàn bộ CSV UTF-8, tối đa 10 MiB |

Phản hồi:

- `OK`: Đã lưu CSV và import cơ sở dữ liệu thành công.
- `OK_DUPLICATE`: `match_id` đã được nhận/import trước đó.
- `OK_CSV_ONLY`: CSV đã được lưu nhưng import cơ sở dữ liệu lỗi; job nền sẽ thử lại.
- `ERROR ...`: Dữ liệu đầu vào không hợp lệ.

## Cơ sở dữ liệu Backend ServerGame

| Bảng | Trường chính | Vai trò |
|---|---|---|
| `matches` | `match_id`, `csv_file_path`, `created_at` | Một bản ghi cho mỗi trận, `match_id` là khóa chính |
| `match_events` | `match_id`, `frame`, vị trí và sự kiện hai bên | Các dòng sự kiện thuộc trận, liên kết bằng khóa ngoại |

## So sánh log backend và schema AI

| Nhóm dữ liệu | Backend PvE 7 cột | Schema AI v1 | Cần làm để huấn luyện trực tiếp |
|---|---|---|---|
| Định danh | `match_id` gửi ngoài CSV | `match_id`, `game_version`, `player_id` | Lưu đầy đủ provenance và phiên bản game |
| Nhân vật | Vị trí và chuỗi event hai bên | Vị trí, action state, cooldown, controller, input | Mở rộng bảng sự kiện hoặc lưu raw CSV v1 |
| Bóng | Không có | Vị trí, quỹ đạo, vận tốc, landing, collision | Bổ sung toàn bộ trạng thái bóng |
| Rally/trận | Không có | last touch, touch count, điểm, đội giao | Bổ sung trạng thái rally và match |
| Thời gian | `Frame` | `frame`, `dt_ms` | Bổ sung `dt_ms` |
| Nhãn AI | Event chuỗi | Intent số theo enum | Chốt quy ước enum và phiên bản schema |

# PHÂN BỔ DUNG LƯỢNG DỰ KIẾN

| Phần | Số trang dự kiến |
|---|---:|
| Phần đầu, danh mục và tài liệu tham khảo | 9–12 |
| Mở đầu | 4–5 |
| Chương 1 | 7–9 |
| Chương 2 | 13–15 |
| Chương 3 | 15–18 |
| Chương 4 | 18–21 |
| Chương 5 | 15–18 |
| Chương 6 | 4–5 |

Các khoảng trên là ngân sách tối đa theo chương, không phải số trang bắt buộc cộng cơ học. Khi hoàn thiện Word, ưu tiên tổng độ dài 80–100 trang bằng cách rút gọn cơ sở lý thuyết phổ thông, tránh lặp lại cùng một kiến trúc ở Chương 3 và Chương 4, đồng thời chuyển bảng schema, lệnh chạy và log dài sang phụ lục.

# DANH SÁCH HÌNH VÀ BẢNG NÊN CHUẨN BỊ

## Hình ảnh và sơ đồ

1. Sơ đồ ngữ cảnh của toàn hệ thống.
2. Kiến trúc bốn phân hệ và ranh giới ba repo.
3. Vòng cập nhật một frame của gameplay native.
4. Luồng quyết định bot lai: luật–model–vật lý–safety mask.
5. Pipeline dữ liệu và huấn luyện AI.
6. Vòng DAgger tự động với MatchRunner.
7. Luồng native snapshot sang Unity presentation.
8. Kiến trúc Backend ServerGame.
9. Sequence diagram game client gửi log lên backend.
10. Luồng `OK_CSV_ONLY` và PendingImportJob.
11. ERD của `matches` và `match_events`.
12. Ảnh gameplay, HUD, điều khiển cảm ứng và hiệu ứng Unity.
13. Biểu đồ kết quả 100 trận của model v10 vòng 2.
14. Roadmap bot profile–Arena–Elo–UI.

## Bảng biểu

1. Bảng yêu cầu chức năng và phi chức năng.
2. Bảng tác nhân và ca sử dụng.
3. Bảng 21 đặc trưng AI theo nhóm.
4. Bảng enum hành động và trạng thái.
5. Bảng cấu hình Random Forest và selfplay v10.
6. Bảng phân công quyết định giữa model, luật và vật lý.
7. Bảng interface native ABI.
8. Bảng packet TCP và phản hồi server.
9. Bảng schema MySQL.
10. Bảng so sánh log backend với schema AI v1.
11. Ma trận kiểm thử Python, C++, Unity và backend.
12. Bảng kết quả model qua các mốc.
13. Bảng kết quả âm và bài học.
14. Bảng hạn chế, tác động và hướng xử lý.

# NGUỒN MẪU THAM KHẢO BỐ CỤC

Ba tài liệu mẫu trong `ProjectTotNghiep-AI/data/` được dùng để tham khảo cách tổ chức phần đầu, chương tổng quan, cơ sở lý thuyết, phân tích–thiết kế, cài đặt–kiểm thử, đánh giá–hướng phát triển, kết luận và phụ lục:

- `[studocu.com] - Báo cáo Đồ án Tốt nghiệp - Xây dựng Website Thương mại Điện tử Tích hợp Chatbot.pdf`.
- `[studocu.com] - Đồ án Tốt Nghiệp - Xây Dựng Website Chia Sẻ Công Thức Nấu Ăn.pdf`.
- `[studocu.com] - Đồ án Tốt Nghiệp Đại Học - Triển Khai Hệ Thống Cloud Trên OpenStack (B21DCVT).pdf`.

Chỉ kế thừa cấu trúc học thuật phù hợp; không sao chép nội dung, cách diễn đạt hoặc mục không liên quan đến đề tài.

# CHECKLIST TRƯỚC KHI CHUYỂN SANG WORD

- [ ] Mọi heading chỉ dùng tối đa ba cấp.
- [ ] Không có số trang nhập thủ công trong mục lục.
- [ ] Không mô tả `origin/Unity` như đã merge vào `main`.
- [ ] Không mô tả uploader game–backend như đã hoàn thành.
- [ ] Không dùng log backend 7 cột làm bằng chứng cho schema AI v1.
- [ ] Không khẳng định load test 20 client đã thành công nếu chưa lưu kết quả chạy.
- [ ] Không mô tả Arena, Elo hoặc PR 2–4 như đã hoàn thành.
- [ ] PR 1 bot profile được ghi là đã hoàn thành trong workspace, chưa hợp nhất.
- [ ] Model v10 vòng 2 được giữ là baseline bất biến.
- [ ] Số liệu model dùng nhất quán: 98/100 trận và 80,3% số điểm.
- [ ] Mọi số liệu thực nghiệm có đường dẫn tới báo cáo, config hoặc log nguồn.
- [ ] Hình và bảng có caption, số thứ tự và được nhắc tới trong nội dung.
- [ ] Thuật ngữ Việt–Anh được dùng nhất quán.
- [ ] Tài liệu tham khảo dùng một chuẩn trích dẫn thống nhất.
- [ ] Phần hạn chế phân biệt rõ lỗi hiện tại, phần chưa tích hợp và hướng phát triển.
- [ ] Các phụ lục dài không làm mục lục nội dung chính vượt quá ba cấp.
