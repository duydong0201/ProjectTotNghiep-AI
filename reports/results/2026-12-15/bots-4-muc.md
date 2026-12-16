# Bốn mức bot Easy / Medium / Hard / Expert trên core mới — 15/12/2026

Script: `scripts/measure_bots.py --matches 240` (seed 9.500.000, 12 tiến trình). Số liệu thô nằm trong
[bots_vs_rule_expert.json](bots_vs_rule_expert.json) và [bots_vs_rule_expert.log](bots_vs_rule_expert.log).

## Cách đo

- Bot ở **sân phải**, đúng như trong game. MatchRunner chạy với `--ml-quick-spike 0.5` (giống MyGame), trận tới
  15 điểm, tối đa 54.000 frame (15 phút).
- Đối thủ ở sân trái:
  - **bot luật**: `--left-expert 0`;
  - **chuyên gia ghi điểm**: `--left-expert 1`, cũng là người thầy mà các bot học theo.
- Mỗi cặp đấu 240 trận, cùng dãy seed. Tổng cộng 4 bot × 2 đối thủ × 240 = **1.920 trận**.
- Mỗi điểm được phân loại theo frame ngay trước khi tỉ số đổi, dựa vào 3 thông tin:
  - **ai chạm bóng cuối**;
  - **cú gì**, có tách cú đập trên không hay dưới đất (theo trạng thái nhảy lúc chạm);
  - **bóng rơi ở đâu**: sân trái, sân phải, hay ngoài biên (lưới x = 1370, biên cuối 650 / 2090).
- Cách đọc kết quả:
  - Người chạm cuối ghi điểm: đó là **cú ăn điểm trực tiếp**.
  - Người chạm cuối mất điểm: đó là **lỗi** của người chạm cuối, hoặc **không đỡ nổi** cú của đối thủ.
- Khoảng tin cậy 95% tính bằng bootstrap theo trận.
- Các model:
  - Easy = `easy_bc_v1_20261214-011443` + profile `easy_weak`;
  - Medium = `medium_bc_v1_w10_20261214-012238` + profile `medium`;
  - Hard = `selfplay_core_v2_20261211-020031/iter01`;
  - Expert = `expert_core_v1_k6s2_20261215`.

## 1. Tỉ lệ thắng

| Bot | Đối thủ | Trận | Trận đánh tới 15 | Thắng trận | % điểm của bot [CI95] | Tỉ số TB (bot–đối thủ) | Chạm / pha |
|---|---|---:|---:|---:|---:|---:|---:|
| Easy | bot luật | 240 | 240 | 39 = **16,2%** [11,7; 21,2] | 21,6% [18,4; 25,0] | 3,8 – 13,8 | 5,0 |
| Medium | bot luật | 240 | 240 | 240 = **100%** | 99,6% [99,4; 99,8] | 15,0 – 0,1 | 6,0 |
| Hard | bot luật | 240 | 240 | 240 = **100%** | 99,5% [99,3; 99,7] | 15,0 – 0,1 | 5,8 |
| Expert | bot luật | 240 | 240 | 240 = **100%** | 100,0% [99,9; 100] | 15,0 – 0,0 | 6,3 |
| Easy | chuyên gia | 240 | 240 | 0 | 0,3% [0,2; 0,5] | 0,1 – 15,0 | 5,2 |
| Medium | chuyên gia | 240 | 240 | 0 | 0,0% | 0,0 – 15,0 | 12,4 |
| Hard | chuyên gia | 240 | 211 | 0 | 6,4% [5,6; 7,1] | 1,0 – 14,8 | 57,5 |
| Expert | chuyên gia | 240 | **21** | 13 = **5,4%** [2,9; 8,8] | **21,7%** [19,8; 23,8] | 2,0 – 7,0 | **116,5** |

Gặp chuyên gia, Expert kéo trận dài tới mức 219/240 trận hết 15 phút mà chưa ai đủ 15 điểm. Trận thắng
được tính cho bên dẫn điểm lúc hết giờ.

Kết quả với người chơi giả lập lấy từ lần đo trước, cùng ngày 15/12:

| Bot | Số trận | % điểm của bot |
|---|---:|---:|
| Easy | 4.800 (1.200 người × 4) | 33,6% |
| Medium | 4.800 | 55,8% |
| Hard | 4.800 | 77,3% |
| Expert | 600 (300 người × 2) | 81,7% |
| Expert, kiểm lại | 600 (300 người khác, seed khác) | 83,9% |

Trên đúng 600 trận ở dòng Expert, Hard được 75,3% và Medium 52,2%. Trên 600 trận ở dòng kiểm lại, Hard được
78,3%.

## 2. Bot ghi điểm bằng cú nào

Số liệu là số điểm, kèm % trên tổng số điểm bot ghi được.

**Gặp bot luật:**

| Cách ghi điểm | Easy (917) | Medium (3.600) | Hard (3.600) | Expert (3.600) |
|---|---:|---:|---:|---:|
| Giao bóng ăn điểm thẳng | **453 (49%)** | 539 (15%) | 581 (16%) | 658 (18%) |
| SpikeMedium dưới đất | 285 (31%) | **1.762 (49%)** | 187 (5%) | 209 (6%) |
| SpikeMedium trên không | 0 | 348 (10%) | **1.157 (32%)** | **1.371 (38%)** |
| SpikeStrong trên không | 0 | 474 (13%) | **1.193 (33%)** | 829 (23%) |
| SpikeStrong dưới đất | 0 | 18 (0,5%) | 0 | 0 |
| Bot luật tự lỗi (Bump ra ngoài hoặc rơi sân mình) | 179 (20%) | 459 (13%) | 482 (13%) | 533 (15%) |

**Gặp chuyên gia:** cả 4 bot chỉ ghi điểm bằng **SpikeMedium dưới đất** (Easy 12, Hard 240, Expert 467 điểm;
Medium 0). Mọi cú đập trên không đều bị chuyên gia đỡ được:

| Bot | SpikeStrong trên không | SpikeMedium trên không |
|---|---:|---:|
| Hard | 23.788 cú, 0 điểm | 10.907 cú, 0 điểm |
| Expert | 25.866 cú, 0 điểm | 13.905 cú, 0 điểm |

## 3. Hiệu quả từng cú: tỉ lệ cú đánh kết thúc pha bóng

Mỗi ô ghi: số lần dùng → ăn điểm / mất điểm.

**Gặp bot luật:**

| Cú | Easy | Medium | Hard | Expert |
|---|---|---|---|---|
| Giao bóng | 878 → **52% ace** | 3.360 → 16% | 3.360 → 17% | 3.360 → **20%** |
| SpikeStrong trên không | – | 561 → 84% | 1.324 → **90%** | 914 → **91%** |
| SpikeMedium trên không | – | 627 → 56% | 1.404 → 82% | 1.827 → 75% |
| SpikeMedium dưới đất | 593 → 48% | 2.000 → **88%** | 263 → 71% | 270 → 77% |
| SpikeLight | 851 → **56% mất điểm** (đập lưới) | 417 → 0 / 0 | 1.312 → 0 / 0 | 1.598 → 0 / 0 |
| Set (chuyền) | 2.185 → **34% mất điểm** (bóng rơi sân mình) | 3.375 → 0,4% mất | 3.084 → 0,6% mất | 3.329 → 0 mất |
| Bump (đỡ) | 5.366 → 1,6% mất | 891 → 0 | 176 → 0 | 435 → 0 |

Ở Hard và Expert, SpikeLight không ăn điểm trực tiếp nhưng ép bot luật đỡ hỏng: Hard 173 lần, Expert 206
lần. Nhóm cú ép đối thủ lỗi nhiều nhất là giao bóng (Medium 199, Hard 215, Expert 187) và SpikeLight.

**Gặp chuyên gia:**

| Cú | Easy | Medium | Hard | Expert |
|---|---|---|---|---|
| SpikeMedium dưới đất | 299 → 4,0% | 116 → 0% | 4.419 → 5,4% | 6.677 → **7,0%** |
| Bump (đỡ qua lưới) → bay ra ngoài | 3.936 → 4,4% | 11.076 → 11,2% | 5.223 → **20,5%** | 4.585 → 10,8% |
| Set → bóng rơi sân mình | 1.573 → 35% | 5.629 → 0% | 47.017 → 0,3% | 54.105 → 0,06% |

## 4. Bot mất điểm vì đâu

**Gặp bot luật:**
- Easy mất 3.320 điểm:
  - 35% là quả Bump của bot luật rơi vào sân bot mà bot không đỡ được;
  - 25% bị giao bóng ăn điểm;
  - 22% tự Set rồi bóng rơi sân mình;
  - 14% SpikeLight đập lưới.
- Medium mất 13 điểm, Hard 18, Expert 1. Gần như toàn bộ là Set xong bóng rơi sân mình.

**Gặp chuyên gia:**

| Lý do | Easy | Medium | Hard | Expert |
|---|---:|---:|---:|---:|
| Bị đập thủng, SpikeStrong trên không và dưới đất | 760 (21%) | 1.732 (48%) | 2.287 (**64%**) | 927 (55%) |
| Bị đập thủng, SpikeMedium và SpikeLight | 870 (24%) | 624 (17%) | 50 (1%) | 26 (2%) |
| Tự Bump ra ngoài biên | 173 (5%) | **1.244 (35%)** | 1.071 (30%) | 494 (29%) |
| Bị giao bóng ăn điểm | 764 (21%) | 0 | 0 | **214 (13%)** |
| Tự Set rơi sân mình | 555 (15%) | 0 | 141 (4%) | 30 (2%) |
| Tự đập lưới (SpikeLight) | 478 (13%) | 0 | 0 | 0 |
| Tổng điểm mất | 3.600 | 3.600 | 3.550 | 1.691 |

## 5. Điểm mạnh, điểm yếu

**Easy**
- Mạnh: vũ khí chính là giao bóng, ace 52% số lần giao. Phù hợp người mới.
- Yếu, đúng như ý đồ của profile `easy_weak` (hụt 20%, đập lưới 35%, không nhảy, chạy chậm):
  - đỡ bóng qua lưới kém;
  - Set hỏng 34%;
  - SpikeLight đập lưới 56%;
  - thua cả bot luật, chỉ thắng 16% số trận.

**Medium**
- Mạnh: gần như không tự lỗi. SpikeMedium dưới đất ăn điểm 88%.
- Yếu:
  - gặp đối thủ giỏi thì không ghi được điểm nào;
  - 35% số điểm mất là tự Bump ra ngoài biên;
  - pha bóng ngắn (12 chạm), tức không cầm cự được lâu.

**Hard**
- Mạnh: đập trên không chính xác nhất (SpikeStrong 90%, SpikeMedium 82%).
- Yếu:
  - Bump ra ngoài 20,5% số lần đỡ khi gặp chuyên gia, cao nhất trong 4 bot;
  - 64% số điểm mất là do không đỡ nổi SpikeStrong.

**Expert**
- Mạnh:
  - phòng thủ tốt nhất: chỉ mất 1.691 điểm trong 240 trận với chuyên gia, Hard mất 3.550;
  - pha bóng dài gấp đôi Hard (116 so với 57 chạm);
  - tỉ lệ Bump ra ngoài chỉ còn 10,8%, một nửa của Hard;
  - ghi điểm bằng SpikeMedium dưới đất hiệu quả nhất (7,0% so với 5,4% của Hard);
  - giao bóng ace 20% trước bot luật, cao nhất trong 3 bot mạnh;
  - là bot duy nhất thắng được chuyên gia (13/240 trận).
- Yếu:
  - **bị giao bóng ăn điểm** 214 lần trước chuyên gia (13% số điểm mất), trong khi Hard không bị lần nào;
  - vẫn mất 55% số điểm vì không đỡ nổi SpikeStrong;
  - trận với đối thủ giỏi thường kéo dài hết giờ.

**Chung cho cả 4 bot**
- **Bot luật không còn phân biệt được Medium, Hard và Expert**: cả ba đều thắng 15–0. Muốn so các mức phải
  dùng người chơi giả lập hoặc chuyên gia.
- Trước đối thủ giỏi, **không cú đập trên không nào ăn điểm**. Nếu muốn bot mạnh hơn nữa, hướng cải thiện là
  cách đập và đỡ cú SpikeStrong, không phải thêm dữ liệu.
- Bot chỉ chơi được ở sân phải, vì core xử lý hai sân khác nhau.

## 6. Sau khi làm yếu Easy và Medium (tối 15/12/2026)

Yêu cầu: Medium chỉ thắng bot luật khoảng 100/240 trận, đồng thời vẫn giữ thứ tự Easy < Medium < Hard.
Các mục 1–5 ở trên là số đo **trước** khi sửa.

**Thay đổi.** Repo game sửa `Source/AI/BotProfile.h`, bản sao profile trong `scripts/measure_m1.py` sửa theo.
- `medium`: đỡ hụt `missProb` 0 → **0,30**.
- `easy_weak`: `missProb` 0,20 → **0,50**.

**Cách chọn mức.** Dò `missProb` của Medium, 240 trận vs bot luật mỗi mức (seed 9.600.000):

| `missProb` | Thắng trận |
|---|---:|
| 0 | 240/240 |
| 0,20 | 206 |
| 0,27 | 133 |
| 0,29 | 113 |
| 0,30 | 99 |
| 0,31 | 95 |
| 0,33 | 79 |
| 0,35 | 68 |
| 0,50 | 12 |

Ở mức 0,30, kiểm lại trên 2 bộ seed mới (9.700.000 / 9.800.000) được 104 và 95 trận.

Các núm khác hầu như không tác dụng: trễ phản xạ 6–10 frame, chạy chậm, bỏ nhảy và temperature 6 vẫn thắng
240/240. Lệch điểm đón 130–135 px cũng ra ~100–116/240, nhưng trước người chơi thì yếu ngang `missProb`.

**Hệ quả.** Mọi cách làm Medium thắng bot luật ~100/240 đều kéo Medium xuống ngang Easy cũ khi gặp người
chơi. Trên 300 người chơi giả lập × 2 trận, bot ghi:

| Bot | % điểm |
|---|---:|
| Easy cũ | 30,8% |
| Medium `missProb` 0,30 | 28,0% |
| Medium lệch điểm đón 135 px | 28,5% |

Vì vậy Easy phải yếu theo. Cũng trên 300 người đó, Easy ghi 26,0% / 22,3% / 19,1% điểm với `missProb`
0,3 / 0,4 / 0,5. Chọn **0,5** để khoảng tin cậy không chồng lên Medium.

### Đo lại 4 bot (1.920 trận, cùng cách đo và seed với mục 1)

Số liệu thô: [bots_vs_rule_expert_v2.json](bots_vs_rule_expert_v2.json) và
[bots_vs_rule_expert_v2.log](bots_vs_rule_expert_v2.log).

| Bot | Đối thủ | Thắng trận | % điểm [CI95] | Tỉ số TB | Trước khi sửa |
|---|---|---:|---:|---:|---|
| Easy | bot luật | 1/240 = **0,4%** | 1,6% [0,9; 2,6] | 0,2 – 15,0 | 39/240, 21,6% |
| Medium | bot luật | **106/240 = 44,2%** [37,9; 50,4] | 39,0% [35,6; 42,2] | 7,8 – 12,3 | 240/240, 99,6% |
| Hard | bot luật | 240/240 | 99,5% | 15,0 – 0,1 | không đổi |
| Expert | bot luật | 240/240 | 100% | 15,0 – 0,0 | không đổi |
| Easy | chuyên gia | 0 | 0,1% | 0,0 – 15,0 | 0,3% |
| Medium | chuyên gia | 0 | 0,0% | 0,0 – 15,0 | 0,0% |
| Hard, Expert | chuyên gia | | không đổi (6,4% / 21,7%) | | |

**Medium mới gặp bot luật, cách ghi điểm (1.881 điểm):**

| Cách ghi điểm | Điểm | Tỉ lệ |
|---|---:|---:|
| Giao bóng ăn điểm thẳng (ace 65% số lần giao) | 1.151 | **61%** |
| SpikeStrong trên không | 285 | 15% |
| SpikeMedium trên không | 206 | 11% |
| SpikeMedium dưới đất | 82 | 4% |
| Bot luật tự lỗi | 155 | 8% |

**Medium mới gặp bot luật, mất điểm vì đâu (2.946 điểm):**

| Lý do | Điểm | Tỉ lệ |
|---|---:|---:|
| Tự Set rồi bóng rơi sân mình (30% số lần Set) | 1.075 | 36% |
| Bị giao bóng ăn điểm | 914 | 31% |
| Không đỡ được quả Bump qua lưới của bot luật | 899 | 31% |

**Easy mới gặp bot luật** mất điểm chủ yếu vì:
- bị giao bóng ăn điểm: 50%;
- không đỡ được quả Bump: 33%;
- tự Set hỏng: 12%.

### Người chơi giả lập (1.200 người × 4 trận mỗi mức, cùng tập người và seed với dữ liệu v1)

`data/skill/sim_players_v2.csv` được sinh bằng `scripts/gen_skill_data.py --players 1200`: 15.600 trận, 21 phút.

Bot ghi được bao nhiêu % điểm:

| Mức | v1 (profile cũ) | v2 (profile mới) |
|---|---:|---:|
| Easy | 33,6% | **20,9%** [19,8; 22,0] |
| Medium | 55,8% | **31,8%** [30,4; 33,2] |
| Hard | 77,3% | 77,2% [75,9; 78,5] |

So từng người: Medium hơn Easy ở 77,4% số người (trước: 94,1%), bằng nhau ở 9,6%. Hard hơn Medium ở 100% số
người (trước: 80,8%).

Kết luận M1: ba mức vẫn tách nhau, nhưng **không còn cách đều**. Easy và Medium chỉ cách 11 điểm %, Medium và
Hard cách 45 điểm %.

Nhãn mới: Easy 203 / Medium 524 / Hard 473 người (v1: 496 / 398 / 306).

### Train lại model đánh giá (`models/skill_eval_v1_20261215-230004`)

Lý do phải train lại: trận xếp hạng đấu với Medium, nên đổi Medium thì cả chỉ số đầu vào lẫn nhãn đều đổi.
Chia train 900 / test 300.

| Cách | CV macro-F1 | Test accuracy | Test macro-F1 | Lệch 2 mức (test) |
|---|---:|---:|---:|---:|
| Baseline (ngưỡng % điểm: Easy < 0,343 ≤ Medium < 0,833 ≤ Hard) | 0,668 | 0,650 | 0,622 | 1,0% |
| Logistic | 0,716 | 0,693 | 0,667 | 0,33% |
| **Random Forest (chọn)** | 0,719 | 0,723 | **0,699** | 0,33% |

**Không đạt M2** (cần macro-F1 ≥ 0,80). Trước khi sửa profile, logistic đạt 0,851.
- Lỗi tập trung ở ranh giới Easy/Medium: trên test, 24/51 người Easy bị xếp thành Medium.
- Nguyên nhân: Easy và Medium giờ gần nhau (21% so với 32%). Ranh giới Medium/Hard thì nằm rất xa (32% so
  với 77%), nên nhãn Medium gom cả người chơi khá mạnh.
