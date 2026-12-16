# Model đánh giá người chơi và 3 mức bot Easy / Medium / Hard — 2026-12-13

| Trường | Giá trị |
|---|---|
| Trạng thái | Draft — chưa làm code (viết quyển đồ án trước, code sau) |
| Branch | game: tách từ `feat/merge-core-axmol` (SpikeMerged); AI: tách từ `feat/model-file` |
| Giai đoạn (PLAN.md) | phần mở rộng: bot theo trình độ người chơi |
| Liên quan | ADR-012, ADR-015, ADR-016; plan `2026-11-07-he-bot-da-cap-do-phong-cach-elo.md` |
| Cập nhật lần cuối | 2026-12-13 |

## 0. Tóm tắt một đoạn (dùng cho mở đầu chương)

Người chơi mới vào game chơi **một trận xếp hạng ngắn** với bot tham chiếu. Từ log trận đó, **model đánh giá
người chơi** tính các chỉ số kỹ năng (đỡ bóng, đập trúng, lỗi tự mất điểm, phản xạ...) và xếp người chơi vào
một trong ba mức **Easy / Medium / Hard**. Mỗi mức có **một model bot riêng** được train để có sức mạnh
tăng dần và đã được kiểm chứng bằng đấu vòng tròn. Sau mỗi vài trận, hệ thống đo lại và cho người chơi lên
hoặc xuống mức. Người chơi luôn có thể tự chọn mức khác.

## 1. Mục tiêu và tiêu chí đạt

| # | Mục tiêu | Đạt khi |
|---|---|---|
| M1 | 3 model bot có sức mạnh tách bạch | Hard thắng Medium ≥ 65% số điểm, Medium thắng Easy ≥ 65% số điểm, khoảng tin cậy 95% không chứa 50% (đấu vòng tròn, đổi sân) |
| M2 | Model đánh giá xếp đúng mức | Trên tập kiểm tra người chơi giả lập: macro-F1 ≥ 0,80 và **không bao giờ lệch 2 mức** (Easy ↔ Hard) quá 2% |
| M3 | Xếp mức "công bằng" với người thật | Pilot: người chơi được xếp mức X ghi được **35–65% số điểm** khi đấu bot mức X ở ≥ 70% số người |
| M4 | Chạy được trong game | Trận xếp hạng → ra mức → bot đúng mức được nạp, không cần build lại; đánh giá chạy < 1 s |

"Mức phù hợp" được **định nghĩa bằng đo đạc**, không bằng cảm tính: mức phù hợp của một người chơi là mức
mà bot ở đó cho người chơi **gần 50% số điểm nhất** (trận cân tài cân sức). Đây là nhãn để train model đánh
giá (mục 4.2).

## 2. Hiện trạng (13/12/2026)

| Hạng mục | Đã có | Còn thiếu |
|---|---|---|
| Lõi game | SpikeMerged = `origin/core-os-lib` `59f1ee5` + AI/Axmol | — |
| Bot mạnh | model **v2 vòng 1** (thắng bot luật 600–4, 300–2) | chưa đo với người chơi |
| Bot yếu hơn | bot luật của lõi; các model core v1, v3, v4 | chưa có bot nào được train để **yếu có chủ đích** |
| Tham số độ khó | `ProfileTiming` (độ trễ phản xạ, sai số điểm đón) trong `AIInputSystem` | chưa chọn tham số cho 3 mức |
| Chạy trận nhanh | `MatchRunner` song song 12 tiến trình, đối thủ là model (`--left-model`) | chưa có chế độ "người chơi giả lập" |
| Log trận | schema v3, ghi từ `MatchRunner` | **game có cửa sổ (`MyGame`) chưa ghi log** → chưa có dữ liệu người chơi trên lõi mới |
| Đánh giá người chơi | — | toàn bộ |
| Đấu vòng tròn + Elo | thiết kế trong plan 2026-11-07 | chưa có code `spike_ai.arena` |

## 3. Kiến trúc tổng thể

```text
 Người chơi mới
      │
      ▼
 Trận xếp hạng (11 điểm, đấu bot Medium) ──► log CSV schema v3
      │
      ▼
 Trích chỉ số kỹ năng (Python / C++)  ──►  vector ~20 chỉ số
      │
      ▼
 Model đánh giá người chơi  ──►  P(Easy), P(Medium), P(Hard)
      │
      ▼
 Chọn mức = argmax (có ngưỡng tin cậy) ──► nạp model bot tương ứng (.bin) + tham số profile
      │
      ▼
 Chơi các trận thường ──► sau mỗi 3 trận: đo lại % điểm → lên/xuống mức (mục 4.4)
```

## 4. Thiết kế chi tiết

### 4.1. Ba model bot Easy / Medium / Hard

Mỗi mức = **một model riêng** (Random Forest 21 feature, cùng định dạng `.bin` đang dùng) **+ một bộ tham số
profile** nhẹ. Model quyết định *đánh gì*, profile quyết định *phản xạ nhanh/chậm*. Cả ba đều qua cùng các
luật chặn an toàn hiện có (không bỏ bóng có chủ đích, không đập phạm luật) để bot yếu **yếu tự nhiên**, không
cố tình thua.

| Mức | Người dạy (nguồn dữ liệu train) | Tham số profile khởi đầu | Mục tiêu sức mạnh |
|---|---|---|---|
| **Hard** | Chuyên gia ghi điểm (ADR-015) + self-play; giữ **v2 vòng 1** hoặc bản tốt hơn nếu có | không giới hạn | mạnh nhất |
| **Medium** | Chuyên gia **"nới"**: chọn cú đập ngẫu nhiên đều trong các cú hợp lệ (không chọn cú tốt nhất), không đập nhanh, không đánh điểm rơi | trễ phản xạ ~5 frame, sai số điểm đón ~40 px | thua Hard ≥ 65% điểm, thắng Easy ≥ 65% |
| **Easy** | **Bot luật cơ bản** của lõi (đỡ, Set, đập đơn giản) | trễ ~9 frame, sai số ~70 px, ngưỡng ra tay cao hơn | thua Medium ≥ 65% điểm |

Cách train Medium và Easy (cùng pipeline `selfplay.py` / `train.py`, khác config):

1. Thêm cờ cho chuyên gia ở `MatchRunner`, ví dụ `--expert-style relaxed` (Medium) và cho phép học từ lượt
   của **bot luật** (`train_on_controllers: [rule]`) cho Easy.
2. Behavior cloning từ người dạy tương ứng, 3–5 vòng self-play, **chọn model theo khoảng mục tiêu** chứ không
   theo "thắng nhiều nhất": giữ vòng có % điểm khi đấu mức kế trên/kế dưới nằm trong khoảng mục tiêu.
3. Nếu model train xong chưa vào khoảng, chỉnh tham số profile theo thứ tự cố định (ADR-016 và plan
   2026-11-07 mục 5): độ trễ phản xạ → sai số điểm đón → nhịp ra quyết định → ngưỡng/temperature.

Kiểm chứng (đấu vòng tròn, `spike_ai.arena`):

- 4 đối thủ: Easy, Medium, Hard, bot luật (mốc cố định). Mỗi cặp 40 trận, đổi sân một nửa, bộ seed riêng.
- Báo **ma trận % điểm**, **Elo** (neo bot luật = 1500), khoảng tin cậy bootstrap theo khối seed.
- Thêm thống kê lối chơi mỗi mức: tỉ lệ J/K/L, đập ngay quả đầu, Bump/Set, độ dài rally (để quyển đồ án
  mô tả mỗi mức chơi khác nhau ra sao, không chỉ mạnh/yếu).

### 4.2. Model đánh giá người chơi

**Bài toán:** phân loại 3 lớp có thứ tự (Easy < Medium < Hard) từ một trận xếp hạng.

**Đầu vào — chỉ số kỹ năng tính từ log trận xếp hạng** (đều tính được từ cột schema v3, góc nhìn người chơi):

| Nhóm | Chỉ số |
|---|---|
| Kết quả | % điểm thắng, hiệu số, độ dài rally trung bình |
| Đỡ bóng | tỉ lệ chạm được bóng khi bóng sang sân mình, tỉ lệ để bóng rơi không chạm |
| Tấn công | số cú đập/rally, tỉ lệ đập vào sân, ra ngoài, vào lưới; tỉ lệ đập ghi điểm ngay; entropy J/K/L |
| Phối hợp | tỉ lệ hoàn thành Set → Jump → Spike, tỉ lệ đập ngay quả đầu |
| Giao bóng | giao ăn điểm, giao hỏng |
| Lỗi | điểm mất do tự đánh hỏng / tổng điểm mất |
| Phản xạ, di chuyển | số frame từ lúc bóng qua lưới tới lúc bắt đầu chạy; khoảng cách tới điểm rơi khi bóng chạm sân |

Chỉ số được **chuẩn hoá theo số rally** để trận dài/ngắn so được với nhau.

**Nhãn (vấn đề khó nhất):** chưa có người chơi thật có nhãn trên lõi mới. Giải pháp hai bước:

1. **Người chơi giả lập** (dữ liệu train chính). Sinh ~600 "người chơi" bằng bot luật/ML với tham số ngẫu
   nhiên trên dải rộng: độ trễ phản xạ 0–25 frame, sai số điểm đón 0–150 px, xác suất bấm sai cú, xác suất
   bỏ lỡ bóng. Mỗi người chơi giả lập:
   - chơi **1 trận xếp hạng** với bot Medium → ra vector chỉ số (đầu vào);
   - chơi **4 trận với mỗi mức** Easy/Medium/Hard → mức cho % điểm gần 50% nhất là **nhãn** (định nghĩa ở mục 1).
     Nếu thua đậm cả bot Easy → Easy; thắng đậm cả bot Hard → Hard.
   - Ước tính ~600 × 13 ≈ 7.800 trận; với 12 tiến trình song song cỡ dưới 1 giờ máy.
2. **Pilot người thật** (chỉ để **hiệu chỉnh và kiểm tra**, không train): ≥ 9 người (3 mới tập, 3 chơi thường,
   3 chơi tốt), có đồng ý dùng dữ liệu. Mỗi người chơi trận xếp hạng rồi 2 trận với mỗi mức (ẩn tên mức).
   Nhãn tính giống bước 1. Đo khoảng cách giữa người giả lập và người thật (phân bố chỉ số, độ chính xác).

**Model:** so sánh 3 cách, chọn cách đơn giản nhất đạt M2:

| Cách | Mô tả | Ghi chú cho đồ án |
|---|---|---|
| Baseline | Ngưỡng trên % điểm thắng trận xếp hạng | để chứng minh model có ích hơn luật đơn giản |
| Hồi quy logistic thứ tự / đa lớp | trên chỉ số đã chuẩn hoá | dễ giải thích, xem được trọng số từng kỹ năng |
| Random Forest nhỏ | cùng họ model và exporter `.bin` đang dùng | nạp được vào C++ không cần thư viện mới |

Chia dữ liệu theo **người chơi giả lập** (không để một người nằm ở cả train lẫn test), seed riêng, không
đụng tập holdout và `split.salt` hiện có. Báo: accuracy, macro-F1, ma trận nhầm lẫn, tỉ lệ lệch 2 mức,
độ quan trọng của từng chỉ số.

**Đầu ra:** xác suất 3 mức. Nếu xác suất lớn nhất < 0,5 thì chọn **mức thấp hơn** trong hai mức cao nhất
(thà dễ hơn một chút còn hơn làm người mới bỏ game).

### 4.3. Trận xếp hạng

- Đấu bot **Medium**, chơi tới **11 điểm** (khoảng 3–4 phút theo độ dài rally đo được: trung vị ~8 s/rally
  khi đấu bot luật, cộng 2,5 s nghỉ mỗi điểm).
- Lý do chọn Medium: người yếu vẫn ghi được vài điểm, người giỏi chưa thắng tuyệt đối → chỉ số phân tán
  đủ để phân biệt. Phương án dự phòng nếu người mới thua trắng quá nhiều: trận xếp hạng đấu Easy.
- Người chơi được chọn **bỏ qua** trận xếp hạng và tự chọn mức.

### 4.4. Điều chỉnh mức sau khi xếp

- Sau mỗi **3 trận** cùng mức: % điểm trung bình > 60% → lên một mức; < 35% → xuống một mức.
- Không đổi mức giữa trận, không đổi sau từng điểm. Chỉ đề xuất, người chơi xác nhận.
- Phần này là luật, không phải model: đơn giản, minh bạch, dễ viết trong đồ án.

## 5. Các bước làm (sau khi viết xong quyển)

### Bước 0 — Hạ tầng (bắt buộc trước mọi thứ)

- [ ] Bật `DatasetLogger` trong `MainScene` (game có cửa sổ), ghi thêm thông tin phiên: mã người chơi ẩn
      danh, loại trận (xếp hạng/thường), mức bot, phiên bản model. Log người chơi để **thư mục riêng**, tách
      khỏi dữ liệu train bot.
- [ ] Nạp model bot theo mức lúc chạy (đã có cơ chế `.bin` / `SPIKE_MODEL_FILE`): 3 file `bot_easy.bin`,
      `bot_medium.bin`, `bot_hard.bin` + tham số profile tương ứng.
- [ ] `spike_ai.arena`: đấu vòng tròn, ma trận % điểm, Elo + bootstrap (PR 3 của plan 2026-11-07).

### Bước 1 — Ba model bot

- [ ] Hard: đo lại v2 vòng 1 trong arena làm mốc.
- [ ] Medium: thêm `--expert-style relaxed`, config `selfplay_core_medium.yaml`, train, chọn vòng theo khoảng mục tiêu.
- [ ] Easy: config `selfplay_core_easy.yaml` học từ bot luật, train.
- [ ] Hiệu chỉnh profile nếu cần; chạy arena chính thức; đạt M1.

### Bước 2 — Người chơi giả lập và dữ liệu đánh giá

- [x] Thêm chế độ người chơi giả lập vào `MatchRunner` (tham số kỹ năng ngẫu nhiên theo seed, chơi ở sân trái
      như người chơi thật — lưu ý lõi bất đối xứng: Bump sân trái là chuyền cho mình, giao tấn công chỉ dành cho PLAYER).
- [x] Script sinh dữ liệu: trận xếp hạng + 3 × 4 trận gán nhãn cho mỗi người chơi giả lập.
- [x] `spike_ai.player_skill`: trích chỉ số kỹ năng từ log (có test trên log mẫu).

### Bước 3 — Model đánh giá

- [x] Train baseline / logistic / RF, chọn model, đạt M2. Ghi `reports/experiments.md`.
- [ ] Export model sang `.bin` (hoặc C++ header), trích chỉ số trong C++ khớp Python (golden test).

### Bước 4 — Tích hợp game

- [ ] Màn hình: trận xếp hạng → kết quả mức (kèm 2–3 kỹ năng nổi bật) → chơi với bot mức đó.
- [ ] Luật lên/xuống mức (mục 4.4), lưu mức trong file cấu hình người chơi.

### Bước 5 — Pilot người thật

- [ ] ≥ 9 người, có đồng ý dùng dữ liệu, ẩn tên mức; đo M3; thu nhận xét độ khó/công bằng/thú vị (thang 1–5).

## 6. Rủi ro

| Rủi ro | Ảnh hưởng | Cách giảm |
|---|---|---|
| Người chơi giả lập khác người thật (bot không bấm sai như người, phản xạ đều) | model đánh giá sai với người thật | thêm nhiễu kiểu người (bấm nhầm cú, chạy quá đà); kiểm tra bằng pilot; nếu lệch nhiều, dùng baseline % điểm |
| Medium/Easy train ra không tách bạch sức mạnh | M1 không đạt | dùng tham số profile để kéo khoảng cách (ADR-016); ghi rõ trong đồ án phần nào do model, phần nào do profile |
| Bot yếu chơi "giả": cố tình để rơi bóng | người chơi thấy vô lý | giữ các luật chặn an toàn; yếu chỉ bằng chọn cú kém hơn và phản xạ chậm hơn |
| Trận xếp hạng quá ngắn → nhiễu | xếp sai | báo khoảng tin cậy; luật lên/xuống mức ở 4.4 sửa dần |
| Lõi game đổi vật lý | toàn bộ model và nhãn mất giá trị | đóng băng commit lõi trong thời gian train; ghi commit vào mọi kết quả |
| Ít người pilot | không khẳng định được cho mọi người chơi | ghi đúng là pilot khả dụng, không phải nghiên cứu đại diện |
| Dữ liệu cá nhân | vi phạm quyền riêng tư | mã ẩn danh, xin đồng ý, không đưa log người chơi vào git |

## 7. Gợi ý mục lục cho quyển đồ án

1. **Bài toán cá nhân hoá độ khó** — vì sao một bot mạnh duy nhất không phù hợp mọi người chơi.
2. **Định nghĩa "mức phù hợp"** — trận cân bằng ~50% điểm; cách đo.
3. **Ba model bot** — nguồn dạy khác nhau (bot luật / chuyên gia nới / chuyên gia đầy đủ), tham số profile,
   kết quả đấu vòng tròn (ma trận % điểm, Elo), lối chơi từng mức.
4. **Model đánh giá người chơi** — chỉ số kỹ năng, người chơi giả lập và cách gán nhãn, so sánh baseline /
   logistic / Random Forest, độ quan trọng của chỉ số.
5. **Tích hợp vào game** — trận xếp hạng, nạp model theo mức, luật lên/xuống mức.
6. **Pilot người chơi** — thiết kế, kết quả, nhận xét.
7. **Hạn chế và hướng phát triển** — khoảng cách người giả lập/người thật, cỡ mẫu pilot, mở rộng thêm
   phong cách (tấn công/phòng thủ), Elo người chơi khi có nhiều dữ liệu.

Các bảng kết quả trong chương 3, 4, 6 **để trống cho tới khi chạy thật**; không ghi số dự kiến như kết quả.

## 8. Nhật ký tiến độ

| Ngày | Việc | Ghi chú |
|---|---|---|
| 2026-12-13 | Lập kế hoạch | Chưa làm code; viết quyển trước |
| 2026-12-14 | Bước 2–3: model đánh giá trên người chơi giả lập | Xem ghi chú bên dưới |
| 2026-12-15 | Đo M1; bot Expert trên core mới; đo 4 bot gặp bot luật / chuyên gia theo từng cú | Xem ghi chú bên dưới |
| 2026-12-15 | Làm yếu Medium (thắng bot luật ~100/240) và Easy; đo lại M1, train lại model đánh giá | M2 không còn đạt — xem ghi chú |

Ghi chú 14/12/2026 (bước 2–3):

- Người chơi giả lập = sân trái của `MatchRunner` với `--left-expert 0|1` (đầu óc: bot luật / chuyên gia ghi
  điểm) và `--left-profile-file` (trễ phản xạ 0–20 frame, lệch điểm đón 0–120 px, đỡ hụt 0–45%, đập hỏng
  0–60%, không nhảy, pha chạy chậm). Tham số rút theo trình độ chung `t = u^0.35` cộng nhiễu riêng
  (`spike_ai.skill_sim`). Đối thủ là đúng 3 bot của game (Easy `easy_weak`, Medium `medium`, Hard không
  profile, `--ml-quick-spike 0.5` như MyGame). Trận tới 15 điểm.
- `scripts/gen_skill_data.py`: 1.200 người, mỗi người 1 trận xếp hạng (vs Medium, seed riêng) + 4 trận với
  mỗi mức để gán nhãn (mức có % điểm gần 50% nhất). 15.600 trận, ~17 phút máy. Nhãn: Easy 496 / Medium 398 /
  Hard 306.
- `scripts/train_skill_eval.py`, 18 chỉ số (`spike_ai.player_skill.FEATURES`), chia theo người chơi: train 900
  (5-fold CV chọn model) / test 300 (seed 1214).

| Cách | CV macro-F1 | Test accuracy | Test macro-F1 | Lệch 2 mức (test) |
|---|---|---|---|---|
| Baseline (ngưỡng % điểm: < 0,348 Easy, ≥ 0,750 Hard) | 0,822 | 0,823 | 0,821 | 0% |
| **Logistic (chọn)** | 0,849 | 0,850 | 0,851 | 0% |
| Random Forest | 0,851 | 0,857 | 0,857 | 0% |

  M2 đạt trên người chơi giả lập. Chọn logistic: ngang RF (kém 0,002 CV), dễ giải thích, xuất sang C++ chỉ là
  vài mảng số (`report.json` → `export`). 45 ca sai trên test đều lệch 1 mức và nằm sát ranh giới nhãn (độ
  chênh khoảng cách tới 50% giữa hai mức gần nhất: ca sai 0,096, ca đúng 0,197).
  Chỉ số quan trọng: % điểm, tỉ lệ lượt chỉ đưa bóng sang (không đập), bóng vào tầm mà hụt, tỉ lệ đỡ được
  bóng, độ dài rally, phản xạ. `quick_spike_rate`, `ace_rate`, `serve_err_rate` luôn 0 ở người giả lập
  (chuyên gia không đập ngay / giao bóng như luật) → chưa đo được, cần dữ liệu người thật.
- Còn lại: M3 (pilot người thật), M4 (trích chỉ số + logistic trong C++, màn hình trận xếp hạng).

Ghi chú 15/12/2026 (đo M1, `scripts/measure_m1.py`):

- **Đấu trực tiếp có đổi sân không dùng được trên lõi mới**: lõi xử lý hai sân khác nhau (sân trái là phía
  người chơi, Bump chuyền bổng cho mình; sân phải là phía bot, Bump đỡ thẳng qua lưới, `AIInputSystem.cpp`
  khối "Bump như AI của core"). Cùng một model tự đấu, sân trái chỉ được: Hard 15,8%, Medium 4,9%, Easy 36,0%
  số điểm (100 trận mỗi mức). Kết quả 200 trận mỗi chiều: Hard>Medium 62,7% [59,9; 65,6] (Hard trái 40,0%,
  Hard phải 99,0%), Medium>Easy 95,1%, Hard>Easy 76,9%. Thứ tự Hard>Easy < Medium>Easy cho thấy con số bị
  lệch sân chi phối, không đo được sức thật.
- Đối thủ chung sân trái thì bão hoà: bot luật thua Medium 99,6% / Hard 99,5% (thắng Easy 76%); chuyên gia
  thắng cả ba (bot được 0,1% / 0,0% / 6,9%).
- **Thước đo chọn cho M1: 1.200 người chơi giả lập** (`data/skill/sim_players_v1.csv`, mỗi người 4 trận với
  mỗi mức, bot luôn ở sân phải như trong game). Bot ghi được trung bình **Easy 33,6% [32,1; 34,9] / Medium
  55,8% [54,0; 57,6] / Hard 77,3% [75,9; 78,6]** số điểm, ba mức cách đều nhau ~22 điểm %. So từng người:
  ghi ít điểm hơn khi gặp Medium so với Easy ở 94,1% số người (bằng 2,8%), khi gặp Hard so với Medium ở
  80,8% (bằng 16,8%: người yếu nhất được 0 điểm ở cả hai), Hard so với Easy 99,9%.
- Kết luận: ba mức tách bạch rõ theo người chơi (mục tiêu thật của M1); tiêu chí "≥ 65% khi đấu trực tiếp có
  đổi sân" của mục 1 không áp được vì lõi không đối xứng hai sân → cần sửa định nghĩa M1 trong quyển.

Ghi chú 15/12/2026 (bot Expert trên core mới, `models/expert_core_v1_k6s2_20261215/README.txt`):

- Đo bằng đối thủ sân trái = chuyên gia ghi điểm (`--left-expert 1`), bot ở sân phải như game: Hard ghi 7,2%.
- DAgger cộng dồn (`scripts/train_expert_core.py`, `configs/expert_core_v1.yaml`, rừng 120/18): 6 vòng × 200
  trận, 0,7 → 4,3 triệu dòng, chỉ lên 8,3% (vòng 4), file 47 MB; vòng 6 dừng giữa lúc fit (nghi hết RAM).
  Thêm dữ liệu không giúp.
- Rừng cỡ Hard (100/14/10), dữ liệu 2–50 trận: sức mạnh dao động rất lớn giữa các model, không theo lượng dữ
  liệu (cùng 6 trận, đổi seed RF: 4,4% → 23,6%). Phép đo thì ổn định (bộ đo và bộ xác nhận khớp, CI hẹp).
  → Cách có ích: train nhiều ứng viên rồi CHỌN.
- Phải chọn bằng người chơi giả lập: model mạnh nhất vs chuyên gia (23,6%) lại yếu hơn Hard với người chơi
  (68,9% so với 75,3%) - nó chỉ bắt bài chuyên gia.
- **Chọn k6s2** (6 trận, seed 2, 1,2 MB): vs chuyên gia 22,1% (xác nhận 22,1%); 300 người chơi giả lập 81,7%
  [79,4; 83,9] (Hard 75,3%, Medium 52,2%); xác nhận trên 300 người khác + seed khác 83,9% [81,7; 86,1] so với
  Hard 78,3%, Hard hơn chỉ ở 22% số người. (Model thử 2 trận cũng mạnh hơn Hard nhờ phòng thủ: bỏ lỡ bóng vào
  tầm 3,4% so với 8,8%, 20 trận vs chuyên gia; chưa đo lối chơi riêng của k6s2.)

Ghi chú 15/12/2026 (đo 4 bot theo từng cú, `scripts/measure_bots.py`, chi tiết ở
[reports/results/2026-12-15/bots-4-muc.md](../../../reports/results/2026-12-15/bots-4-muc.md)):

- Cách đo: 1.920 trận, gồm 4 bot × 2 đối thủ (bot luật, chuyên gia) × 240 trận. Bot ở sân phải,
  `--ml-quick-spike 0.5`, seed 9.500.000. Mỗi điểm được phân loại theo người chạm bóng cuối, loại cú (đập
  trên không hay dưới đất) và chỗ bóng rơi.
- Gặp bot luật:
  - Easy thắng 39/240 trận (16,2%), ghi 21,6% số điểm.
  - Medium, Hard, Expert đều thắng 240/240, tỉ số 15–0 (99,5–100% số điểm). Bot luật đã bão hoà, không dùng
    để xếp 3 mức trên được.
- Gặp chuyên gia:

  | Bot | Thắng trận | % điểm |
  |---|---:|---:|
  | Easy | 0 | 0,3% |
  | Medium | 0 | 0% |
  | Hard | 0 | 6,4% |
  | Expert | 13/240 (5,4%) | 21,7% |

  Trận của Expert kéo dài: 116 chạm mỗi pha, chỉ 21/240 trận đánh tới 15 điểm, còn lại hết giờ.
- Điểm mạnh theo cú:
  - Easy ghi điểm chủ yếu bằng giao bóng (ace 52% số lần giao, chiếm 49% số điểm).
  - Medium: SpikeMedium dưới đất ăn điểm 88%.
  - Hard: SpikeStrong trên không 90%, SpikeMedium trên không 82%.
  - Expert: SpikeStrong trên không 91%, giao bóng ace 20%, phòng thủ tốt nhất. Gặp chuyên gia, Expert mất
    1.691 điểm (Hard mất 3.550), và Bump đỡ qua lưới chỉ bay ra ngoài 10,8% (Hard 20,5%).
- Gặp chuyên gia, **chỉ SpikeMedium dưới đất ăn được điểm**. Hard đập SpikeStrong trên không 23.788 lần,
  Expert 25.866 lần, đều 0 điểm.
- Điểm yếu:
  - Easy: Set hỏng 34%, SpikeLight đập lưới 56%. Đây là ý đồ của profile `easy_weak`.
  - Medium: 35% số điểm mất là tự Bump ra ngoài biên.
  - Hard: 64% số điểm mất là không đỡ nổi SpikeStrong.
  - Expert: bị giao bóng ăn điểm 214 lần (13% số điểm mất), trong khi Hard 0 lần; còn 55% số điểm mất là
    không đỡ nổi SpikeStrong.

Ghi chú 15/12/2026 tối (làm yếu Medium theo yêu cầu, chi tiết ở mục 6 của
[bots-4-muc.md](../../../reports/results/2026-12-15/bots-4-muc.md)):

- Yêu cầu: Medium chỉ thắng bot luật khoảng 100/240 trận.
- Thay đổi trong `BotProfile.h` của repo game:
  - `medium`: `missProb` 0 → 0,30;
  - `easy_weak`: `missProb` 0,20 → 0,50.
  Easy phải yếu theo, vì Medium mới gặp người chơi chỉ còn ngang Easy cũ (28,0% so với 30,8% điểm).
- Vs bot luật (240 trận mỗi mức):
  - Medium thắng **106/240** (44,2%), dò trên 3 bộ seed: 99 / 104 / 95;
  - Easy thắng 1/240;
  - Hard và Expert không đổi.
- M1 trên 1.200 người chơi giả lập (`data/skill/sim_players_v2.csv`, 15.600 trận): Easy **20,9%** / Medium
  **31,8%** / Hard 77,2% điểm. Medium hơn Easy ở 77,4% số người (trước 94,1%), Hard hơn Medium ở 100% số người.
  Ba mức vẫn tách nhau nhưng không cách đều: Easy–Medium cách 11 điểm %, Medium–Hard cách 45 điểm %.
- Model đánh giá train lại (`models/skill_eval_v1_20261215-230004`, chọn RF): test macro-F1 **0,699**, CV 0,719,
  lệch 2 mức 0,33% → **không đạt M2** (cần ≥ 0,80; bản cũ đạt 0,851). Lỗi dồn ở ranh giới Easy/Medium.
- Hướng có thể sửa (chưa làm):
  - nâng Medium lên giữa hai mức, khoảng 50% điểm với người chơi; khi đó Medium sẽ thắng bot luật gần 240/240;
  - hoặc đổi định nghĩa nhãn hay chỉ số cho hợp với thang mới.

Ghi chú 16/12/2026 (độ đa dạng cú tấn công, `scripts/measure_attack_diversity.py`, chi tiết ở
[reports/results/2026-12-16/da-dang-cu-tan-cong.md](../../../reports/results/2026-12-16/da-dang-cu-tan-cong.md)):

- 240 trận mỗi bot vs bot luật, profile mới. Entropy loại cú đập (6 loại): Easy 0,34, Medium 0,69, Hard 0,70,
  Expert 0,68. Cú đập/trận 1,5 / 5,0 / 17,9 / 19,2; lặp cùng loại 61 / 35 / 28 / 32%.
- Easy: 70% là đập nhẹ dưới đất, 95% số đó không qua lưới. Medium: chủ yếu cú vừa / mạnh trên không (39% / 38%),
  rơi giữa sân. Hard: 3 cú trên không gần đều (~31–33%), rơi sâu, ghi trực tiếp 59%.
- Cú nhẹ trên không không bao giờ ghi điểm trực tiếp ở mọi bot; điểm rơi do loại cú quyết định (~6/30 tổ hợp).

## 9. Tổng kết

(Điền khi xong.)
