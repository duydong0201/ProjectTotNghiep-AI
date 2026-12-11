# Chuyển bot AI sang lõi `core-os-lib` — 2026-12-09

| Trường | Giá trị |
|---|---|
| Trạng thái | Blocked (chờ chốt các câu hỏi ở mục 0) |
| Branch | game: `feat/ml-bot-core` tách từ `origin/core-os-lib`; AI: `feat/schema-v3-core` |
| Giai đoạn (PLAN.md) | tích hợp model vào game |
| Cập nhật lần cuối | 2026-12-09 |

## 0. Cần chốt trước khi làm

1. **Chủ lõi C++ (Thành) cho phép sửa `Source/`.** Quy tắc ở nhánh `workspace-root` khoá ghi thư mục này.
2. **Commit lõi nào làm mốc.** Lõi đang đổi gameplay liên tục (gần nhất `f5b46f4`, 07/12). Mỗi lần đổi vật lý
   là dữ liệu và model cũ mất giá trị. Đề xuất: đóng băng một tag trong thời gian train.
3. **`MultiplierReality` Unity dùng khi chơi thật** (mặc định lõi 1.0, comment trong bot nhắc 2.0). Train phải dùng đúng số đó.
4. **Chỉ số nhân vật** (atk/def/spd/jump) khi train: cố định hay ngẫu nhiên theo khoảng của chiến dịch.
5. **Phạm vi hành động bản đầu.** Đề xuất bỏ Slide, Feint, giao bóng tấn công (2 pha giữ nút).

## 1. Mục tiêu

Bot trong game Unity chạy bằng model học trên chính luật của `core-os-lib`, đổi model và độ khó bằng file.
Đạt khi: thắng bot luật hiện tại của lõi ở ≥ 70% số điểm trên bộ seed để dành, và chơi được trên Windows lẫn Android.

## 2. Hiện trạng (khảo sát tại `f5b46f4`)

| Hạng mục | `core-os-lib` | Bản v10 (`feat/dong`) |
|---|---|---|
| Bot | luật, 523 dòng, **gắn cứng `OPPONENT_1`**, đỡ 1 chạm | model + luật chặn, điều khiển được hai bên |
| Chạy không cửa sổ | có `SimDiagRunner` (chẩn đoán), chưa có bộ sinh trận | `MatchRunner` |
| Ghi log train | không có | `DatasetLogger` 37 cột |
| Feature / model | không có | `MlFeaturesV1`, header Random Forest |
| Nhảy | 27 tick + treo đỉnh 6 tick, chỉ đập khi đạt 80% độ cao, theo chỉ số jump | 30 frame |
| Hành động mới | Slide, Feint, PrepareAttackServe, LaunchAttackServe | không có |
| Ngẫu nhiên | `std::rand` ở bot, luật điểm, slow-mo | mt19937 + `std::rand` |
| Trạng thái toàn cục | `SimulationRuntime::GetInstance`, `g_multiplierReality`, `InputMapping`, `TestTrajectory` | `RunMode` |
| Slow-mo | bỏ qua tick ngẫu nhiên | không có |

Giống nhau: lưới x = 1370, mặt sân y = 265, tốc độ 7, 15 điểm, tối đa 3 chạm, quỹ đạo parabol.

**Kết luận:** model v10 không dùng lại được. Dùng lại được: `ModelFile` (đọc `.bin`), `BotProfileFile`,
`ProfileTiming`, pipeline train/export, cách làm DAgger.

## 3. Các bước

Mỗi bước là một PR, xong và kiểm chứng được rồi mới sang bước sau.

- [ ] **P0. Mốc nền.** Build `core-os-lib`, chạy test sẵn có, ghi lại kết quả trước khi sửa gì.
- [ ] **P1. Điều khiển được hai bên, không đổi hành vi.** Tham số hoá `AIInputSystem` theo entity và hướng sân
      (đang cứng `AI_ATTACK_DIRECTION = -1`, `rightScore`). Kiểm chứng: cùng seed, cùng chuỗi snapshot trước và sau.
- [ ] **P2. Bộ sinh trận `SpikeMatchRunner`.** Dùng `SimulationRuntime`, seed theo trận, tắt slow-mo hoặc
      không ghi tick bị bỏ qua. Kiểm chứng: chạy lại cùng seed cho log giống hệt.
- [ ] **P3. Schema v3 và log.** Sửa `schema/` trước, rồi `features.py` và bản C++. Thêm trạng thái nhảy
      (đang lên/treo/rơi, % độ cao) và chỉ số nhân vật. Kiểm chứng: so feature C++ với Python trên cùng log.
- [ ] **P4. Giáo viên.** Viết lại chuyên gia theo vật lý mới (set → nhảy → đập), dựa trên các hàm dự đoán
      điểm rơi có sẵn trong bot lõi. Kiểm chứng: chuyên gia thắng bot luật ≥ 75% điểm.
      Không đạt thì dừng ở đây để xem lại, vì model học theo sẽ không hơn giáo viên.
- [ ] **P5. Train.** BC rồi DAgger trên log mới. Chia tập theo trận, salt riêng cho dữ liệu v3,
      không đụng holdout. Kiểm chứng: mục tiêu ở mục 1.
- [ ] **P6. Đưa vào DLL.** Luật chặn + `ModelFile`; thêm `Sim_LoadModel(path)` và `Sim_SetBotProfile(...)`.
      Không đổi layout snapshot 4772 byte. Lỗi nạp thì quay về bot luật.
- [ ] **P7. Unity.** Đưa `.bin` vào `StreamingAssets` (Android phải chép ra `persistentDataPath` rồi mới đọc),
      nối Easy/Medium/Hard của chiến dịch vào profile. Kiểm chứng: chơi thử trên Windows và Android.
- [ ] **P8. Cân độ khó** lại 3 mức bằng trận tự chơi. Số của v10 không dùng lại được.
- [ ] Server gửi vector độ khó: việc riêng, làm sau P7.

## 4. Rủi ro

| Rủi ro | Ứng phó |
|---|---|
| Lõi đổi vật lý trong lúc train | đóng băng tag; ghi commit lõi vào mọi log và model |
| Model nặng ~13 MB, nạp chậm trên điện thoại | đo ở P7; giảm số cây hoặc độ sâu nếu cần |
| Chuyên gia mới yếu | cổng kiểm tra ở P4 |
| Không kịp tiến độ đồ án | **phương án rút gọn:** P0 → P1 → thêm `Sim_SetBotProfile` cho bot luật (trễ phản ứng, sai số đón bóng) để có 3 độ khó trong Unity; báo cáo phần ML trên bản Axmol |

Ước lượng thô (một người): đầy đủ 3–4 tuần, rút gọn 3–5 ngày. Chưa đo, chỉ để so sánh hai phương án.

## 5. Nhật ký tiến độ

| Thời gian | Nội dung | Quyết định / vướng mắc |
|---|---|---|
| 2026-12-09 | Tạo plan sau khảo sát | chờ mục 0; chưa sửa code lõi |
| 2026-12-09 | Hạn đồ án dưới 1 tháng | đề xuất: rút gọn trước (đến 15/12); chỉ thử P2–P4 nếu còn thời gian, mốc quyết định 21/12 |

## 6. Tổng kết

> Chỉ điền khi Completed hoặc Cancelled.
