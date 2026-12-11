# Architecture Decision Records (ADR)

Mỗi quyết định kỹ thuật **đáng kể** là một file: bối cảnh, các lựa chọn, quyết định, hệ quả.
Các ADR này cũng là nguồn trực tiếp cho chương "Phương pháp" của báo cáo đồ án.

## Khi nào viết ADR?

Khi quyết định khó đảo ngược, ảnh hưởng nhiều phần, hoặc nhiều khả năng hội đồng sẽ hỏi "tại sao".
Không cần ADR cho chi tiết nhỏ như tên biến hay một hyperparameter.

## Quy ước

- Tên file: `adr-NNN-<slug-khong-dau>.md`, đánh số tăng dần, không dùng lại số.
- Trạng thái: `Proposed` → `Accepted` → (`Superseded by ADR-xxx` | `Deprecated`).
- **Không sửa nội dung ADR đã Accepted.** Đổi ý thì viết ADR mới rồi đánh dấu ADR cũ là Superseded.

## Mẫu

```markdown
# ADR-NNN: <Tiêu đề>

- Trạng thái: Proposed | Accepted | Superseded by ADR-xxx
- Ngày: YYYY-MM-DD

## Bối cảnh
## Các lựa chọn đã xét
## Quyết định
## Hệ quả
```

## Danh sách

| ADR | Tiêu đề | Trạng thái |
|---|---|---|
| [001](adr-001-behavior-cloning.md) | Dùng Behavior Cloning thay vì Reinforcement Learning | Accepted |
| [002](adr-002-custom-cpp-exporter.md) | Tự viết exporter C++ cho model cây thay vì dùng m2cgen | Accepted |
| [003](adr-003-agent-view-mirroring.md) | Chuẩn hoá góc nhìn bằng cách lật sân qua lưới | Accepted |
| [004](adr-004-data-split-strategy.md) | Chiến lược chia dữ liệu và đánh giá theo từng loại dữ liệu | Accepted |
| [005](adr-005-rebuild-v0-frames.md) | Dựng lại frame cho log v0 trước khi tính feature | Accepted |
| [006](adr-006-conditional-spike-choice-target.md) | Tách việc chọn cú đập thành nhãn có điều kiện `spike_choice` | Accepted |
| [007](adr-007-no-temporal-features-for-spike-choice.md) | Không dùng feature vận tốc cho `spike_choice` trên schema v0 | Accepted |
| [008](adr-008-synthetic-data-for-pipeline-validation.md) | Dữ liệu tổng hợp để kiểm chứng pipeline và dựng learning curve | Accepted |
| [009](adr-009-derive-touch-kind-for-v1-logs.md) | Suy ra cột `rally_last_touch_kind` cho log v1 | Accepted |
| [010](adr-010-sequence-features-do-not-help-offline.md) | Feature chuỗi phối hợp (schema v2) không giúp offline | Accepted - cần đo lại sau ADR-011 |
| [011](adr-011-label-leakage-from-logging-order.md) | Rò rỉ nhãn do thứ tự ghi log - ghép nhãn lùi một frame | Accepted |
| [012](adr-012-hybrid-model-decides-physics-times-jump.md) | Model quyết định đánh gì, vật lý quyết định lúc nhảy | Accepted - từ 23/10 model quyết có nhảy (ADR-015), chưa đo với người |
| [013](adr-013-evaluate-with-game-policy.md) | Đo model bằng đúng cách bot ra quyết định trong game, trên mọi frame | Accepted |
| [014](adr-014-self-imitation-selfplay.md) | Vòng tự học tự động: bot ML học từ những pha chính nó thắng | Accepted |
| [015](adr-015-scoring-expert-dagger.md) | Chuyên gia ghi điểm bằng quy tắc làm người dạy cho DAgger tự động | Accepted |
| [016](adr-016-bot-profiles-v10.md) | Profile điều khiển bên ngoài model v10 bất biến | Accepted |
