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

- [ ] Thêm chế độ người chơi giả lập vào `MatchRunner` (tham số kỹ năng ngẫu nhiên theo seed, chơi ở sân trái
      như người chơi thật — lưu ý lõi bất đối xứng: Bump sân trái là chuyền cho mình, giao tấn công chỉ dành cho PLAYER).
- [ ] Script sinh dữ liệu: trận xếp hạng + 3 × 4 trận gán nhãn cho mỗi người chơi giả lập.
- [ ] `spike_ai.player_skill`: trích chỉ số kỹ năng từ log (có test trên log mẫu).

### Bước 3 — Model đánh giá

- [ ] Train baseline / logistic / RF, chọn model, đạt M2. Ghi `reports/experiments.md`.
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

## 9. Tổng kết

(Điền khi xong.)
