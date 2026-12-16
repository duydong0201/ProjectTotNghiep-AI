# Độ đa dạng cú tấn công của 3 mức bot (16/12/2026)

## 1. Cách đo

- **Bot được đo:** Easy, Medium, Hard (profile mới ngày 15/12: Easy `missProb` 0,50, Medium 0,30). Expert chạy kèm để so sánh.
- **Đối thủ:** bot luật, sân trái.
- **Số trận:** 240 trận mỗi bot, 960 trận tổng. Seed 9.500.000 + i·10.000, giống lần đo 15/12.
- **Script:** `python scripts/measure_attack_diversity.py --matches 240 --json reports/results/2026-12-16/attack_diversity.json`. Số liệu thô nằm ở `attack_diversity.json` và `.log`.
- **Cú tấn công là gì:** mọi cú đập (Spike) bot chạm bóng, tức `rally_last_touch_kind` = 7, 8 hoặc 9. Có 3 lực (Light = nhẹ, Medium = vừa, Strong = mạnh). Mỗi lực tách theo lúc chạm bóng bot đang trên không hay dưới đất (`o_airborne`). Tổng cộng 6 loại cú.
- **Điểm rơi:** lấy từ `ball_landing_x`, là điểm rơi dự kiến mà game tính ngay lúc chạm. Chia 5 vùng:

  | Vùng | x (px) |
  |---|---|
  | Sâu | 650–890 |
  | Giữa | 890–1130 |
  | Sát lưới | 1130–1370 |
  | Ngoài | < 650 |
  | Không qua lưới (bóng rơi lại sân bot) | ≥ 1370 |

- **Chỉ số đa dạng:**
  - Entropy chuẩn hoá H/log K: 0 là chỉ dùng 1 loại, 1 là dùng đều mọi loại.
  - Số loại hiệu dụng exp(H): bot dùng "như thể" có bấy nhiêu loại cú đều nhau.
  - Tỉ lệ lặp: tỉ lệ cú đập liền sau trong cùng trận có cùng loại với cú trước. Càng cao càng dễ đoán.
- **Ghi trực tiếp:** sau cú đập không ai chạm thêm và bot được điểm. Chỉ số này phụ thuộc đối thủ, ở đây là bot luật.

## 2. Tổng quan

| Bot | Cú đập (/trận) | Entropy loại cú (/6) | Số loại hiệu dụng | Entropy vùng rơi (/5) | Cặp loại × vùng hiệu dụng (/30) | Lặp lại cùng loại | Ghi trực tiếp |
|---|---:|---:|---:|---:|---:|---:|---:|
| Easy | 368 (1,5) | 0,34 | 1,8 | 0,57 | 2,5 | 61,0% | 9,0% |
| Medium | 1.188 (5,0) | 0,69 | 3,4 | 0,56 | 6,4 | 34,5% | 48,4% |
| Hard | 4.303 (17,9) | **0,70** | **3,5** | 0,63 | **6,5** | **27,8%** | **59,0%** |
| Expert (tham chiếu) | 4.609 (19,2) | 0,68 | 3,4 | 0,65 | 6,1 | 31,7% | 52,3% |

## 3. Từng bot dùng cú nào nhiều, cú nào ít

Bảng dưới gồm toàn bộ cú đập của 240 trận. "Tốc độ" là |`ball_speed`| lúc chạm. "Rơi" là điểm rơi trung bình ± độ lệch chuẩn (px).

**Easy**

| Cú | Số lần | Tỉ lệ | Ghi trực tiếp | Tốc độ | Rơi | Vùng rơi chính |
|---|---:|---:|---:|---:|---:|---|
| SpikeLight dưới đất | 258 | **70,1%** | 0% | 5,8 | 1546 ± 107 | **không qua lưới 95%** |
| SpikeMedium dưới đất | 110 | 29,9% | 30,0% | 36,2 | 909 ± 82 | giữa 75%, sâu 25% |

**Medium**

| Cú | Số lần | Tỉ lệ | Ghi trực tiếp | Tốc độ | Rơi | Vùng rơi chính |
|---|---:|---:|---:|---:|---:|---|
| SpikeMedium trên không | 467 | **39,3%** | 44,1% | 38,9 | 939 ± 98 | giữa 66%, sâu 33% |
| SpikeStrong trên không | 456 | 38,4% | 62,5% | 68,2 | 941 ± 81 | giữa 72%, sâu 28% |
| SpikeLight trên không | 143 | 12,0% | 0% | 6,0 | 1153 ± 47 | sát lưới 75%, giữa 25% |
| SpikeMedium dưới đất | 119 | 10,0% | 68,9% | 36,7 | 871 ± 98 | sâu 72%, giữa 28% |
| SpikeStrong dưới đất | 3 | **0,3%** | 2/3 | 63,0 | 885 | sâu |

**Hard**

| Cú | Số lần | Tỉ lệ | Ghi trực tiếp | Tốc độ | Rơi | Vùng rơi chính |
|---|---:|---:|---:|---:|---:|---|
| SpikeMedium trên không | 1.404 | **32,6%** | 82,4% | 38,7 | 810 ± 95 | sâu 80%, giữa 20% |
| SpikeStrong trên không | 1.324 | 30,8% | **90,1%** | 70,3 | 859 ± 84 | sâu 70%, giữa 30% |
| SpikeLight trên không | 1.312 | 30,5% | 0% | 5,6 | 1133 ± 62 | sát lưới 56%, giữa 44% |
| SpikeMedium dưới đất | 263 | **6,1%** | 71,1% | 39,6 | 892 ± 85 | sâu 51%, giữa 49% |

**Expert (tham chiếu)**

| Cú | Số lần | Tỉ lệ | Ghi trực tiếp | Tốc độ | Rơi | Vùng rơi chính |
|---|---:|---:|---:|---:|---:|---|
| SpikeMedium trên không | 1.827 | **39,6%** | 75,0% | 39,8 | 844 ± 94 | sâu 72%, giữa 28% |
| SpikeLight trên không | 1.598 | 34,7% | 0% | 5,6 | 1131 ± 62 | sát lưới 57%, giữa 43% |
| SpikeStrong trên không | 914 | 19,8% | 90,7% | 67,9 | 851 ± 94 | sâu 77%, giữa 23% |
| SpikeMedium dưới đất | 270 | **5,9%** | 77,4% | 43,5 | 953 ± 37 | giữa 97% |

**Không bot nào dùng:**
- SpikeLight trên không và SpikeStrong trên không ở Easy. Profile `easy_weak` có `noJump`, nên Easy không bao giờ nhảy đập.
- SpikeLight dưới đất ở Medium, Hard và Expert.
- SpikeStrong dưới đất ở Hard và Expert. Medium chỉ dùng 3 lần trong 240 trận.

## 4. Nhận xét

1. **Easy gần như chỉ có 1 cú.**
   - Easy dùng ~1,8 loại hiệu dụng, và 61% cú đập lặp lại đúng cú trước.
   - Cú dùng nhiều nhất là đập nhẹ dưới đất (70%). Cú này không có tác dụng tấn công: 95% không qua lưới mà rơi lại sân Easy. Đây là nguồn mất điểm "bot | SpikeLight(dat)" đã thấy trong báo cáo 15/12.
   - Cú ghi điểm duy nhất là SpikeMedium dưới đất: 30% số lần thành điểm.
2. **Medium đa dạng loại cú ngang Hard, nhưng đánh nông và ít đánh.**
   - Entropy loại cú: 0,69 so với 0,70 của Hard.
   - Điểm khác thứ nhất là số lần tấn công: 5 cú đập/trận so với 17,9 của Hard. Lý do là đỡ hụt 30% làm pha bóng kết thúc sớm.
   - Điểm khác thứ hai là điểm rơi: cú mạnh và vừa của Medium rơi giữa sân 66–72%, còn Hard rơi sâu 70–80%. Khả năng cao là do profile Medium (`landingErrorPx` 25, `reactionDelayFrames` 2) làm bot đứng lệch chỗ khi chạm bóng, nên cú đánh kém sâu và kém hiểm. Điều này chưa được kiểm chứng riêng. Tỉ lệ ghi trực tiếp vì vậy thấp hơn: SpikeStrong 62,5% so với 90,1%.
   - Medium hay lặp cú hơn Hard: 34,5% so với 27,8%. Nghĩa là Medium dễ đoán hơn.
3. **Hard đa dạng nhất và khó đoán nhất.**
   - Ba cú trên không (vừa, mạnh, nhẹ) được dùng gần đều nhau, mỗi cú ~31–33%.
   - Tỉ lệ lặp thấp nhất (27,8%), tỉ lệ ghi trực tiếp cao nhất (59%).
   - Cú ít dùng nhất là SpikeMedium dưới đất (6,1%).
4. **Expert khác Hard ở chỗ ưu tiên cú vừa (40%) và cú nhẹ (35%), ít cú mạnh (20%).** Vì vậy Expert hơi kém đa dạng hơn Hard: entropy 0,68 so với 0,70.
5. **Điểm chung của mọi bot:**
   - **Cú nhẹ trên không không bao giờ ghi điểm trực tiếp (0%).** Bóng chậm (tốc độ ~6, so với 39 của cú vừa và 68 của cú mạnh) và rơi sát lưới, nên bot luật luôn đỡ được. Cú này chỉ có tác dụng đổi nhịp. Nó vẫn chiếm 30–35% số cú đập của Hard và Expert.
   - **Vùng rơi bị loại cú quyết định:** cú vừa và mạnh không bao giờ rơi sát lưới, cú nhẹ không bao giờ rơi sâu. Không bot nào đánh ra ngoài.
   - Do đó, dù có 30 tổ hợp loại × vùng, mỗi bot chỉ thực sự dùng ~6. Đa dạng điểm rơi chủ yếu đến từ đa dạng loại cú.
   - Trong cùng một loại cú, điểm rơi chỉ dao động ±80–100 px (khoảng 1–1,2 m).

## 5. Gợi ý (chưa làm)

- **Muốn Medium dễ chịu nhưng "trông" đa dạng:** giữ nguyên, vì entropy loại cú của Medium đã ngang Hard.
- **Muốn Easy bớt tự làm hỏng:** giảm trọng số cú nhẹ dưới đất của Easy. Đánh đổi là Easy sẽ mạnh lên.
- **Muốn bot tấn công đa dạng hơn:** cần thêm biến thể điểm rơi trong cùng một loại cú (ví dụ cú mạnh rơi sát lưới, cú nhẹ bỏ nhỏ sâu). Việc này đụng vào core: hiện điểm rơi chỉ phụ thuộc lực đập và vị trí chạm bóng, model không chọn được hướng.
