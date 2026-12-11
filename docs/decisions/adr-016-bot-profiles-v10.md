# ADR-016: Profile điều khiển bên ngoài model v10

- **Ngày:** 07/11/2026
- **Trạng thái:** Accepted
- **Liên quan:** ADR-012, ADR-013, ADR-015

## Bối cảnh

Game cần đối thủ cho nhiều trình độ và phong cách. Model `selfplay_expert_v10` vòng 2 là bot chuẩn đang
dùng; người dùng yêu cầu giữ nguyên model và policy gốc. Elo đo tương quan sức mạnh, không xác định
phong cách hoặc tự huấn luyện bot.

## Các lựa chọn đã xét

1. Train một model mới cho từng cấp độ/phong cách: có thể học hành vi khác biệt sâu hơn nhưng cần thêm
   dữ liệu, train, đánh giá và quản lý nhiều artifact.
2. Giữ v10 bất biến, tạo các profile điều khiển bên ngoài: triển khai và so sánh nhanh, nhưng mức đa dạng
   bị giới hạn bởi model và luật di chuyển hiện có.

## Quyết định

Chọn phương án 2 cho phiên bản đầu. `expert_original` dùng đường policy/RNG legacy. Năm profile thử nghiệm
đọc cùng model, điều chỉnh ngưỡng, nhảy, trọng số hành động, phản ứng và sai số điểm đón. Lịch phản ứng áp
dụng cho cả ML và luật dự phòng; các cú đập vẫn qua kiểm tra an toàn. Chọn profile qua biến môi trường,
không sửa schema log hoặc artifact model.

`V10BaselineRunner` chỉ dùng header v10 trong `Generated/`, đối chiếu SHA-256 và chạy golden test. Target
`MatchRunner` cũ vẫn giữ cơ chế `GeneratedAuto/` cho self-play. Trước/sau thay đổi, so sánh log cùng seed.
Giải đấu ML-vs-ML và Elo là công việc tiếp theo, không suy ra Elo từ các trận thăm dò với bot luật.

## Hệ quả

- Ba log v10 seed 30000000 khớp byte-for-byte trước/sau thay đổi; model hash không đổi. Đây là hồi quy
  headless có giới hạn, không thay cho kiểm thử người chơi thật.
- Kết quả smoke chỉ cho thấy profile có thể chạy; Rookie/Normal và các nhãn phong cách chưa được xác nhận
  bằng đấu vòng tròn hoặc pilot người chơi. Thông số có thể được hiệu chỉnh mà không thay model gốc.
- Lịch profile tích lũy thời gian ở 60 Hz, còn timestep vật lý game chính hiện dùng delta render. Không coi
  đó là fixed-step toàn cục; cần tiếp tục đánh giá khi thay đổi runtime.
- Lựa chọn nhiều model chuyên biệt vẫn có thể được xem xét sau khi có dữ liệu và kết quả đánh giá phù hợp.
