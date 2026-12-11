# Hệ bot đa cấp độ, phong cách và Elo — 2026-11-07

| Trường              | Giá trị                                                                    |
| ------------------- | -------------------------------------------------------------------------- |
| Trạng thái          | Active — PR 1 triển khai và kiểm thử tại workspace; PR 2–4 chưa triển khai |
| Branch              | Game: `feat/bot-profile-runtime`; AI: `feat/bot-arena-elo`                 |
| Giai đoạn (PLAN.md) | GĐ7 — Mở rộng                                                              |
| Cập nhật lần cuối   | 2026-11-30                                                                 |

## 1. Mục tiêu

Xây dựng hệ thống bot phục vụ người chơi từ mới tập đến trình độ cao, gồm nhiều cấp độ và phong cách có thể
đo được. Sức mạnh được xếp hạng bằng Elo và ma trận thắng–thua; phong cách được xác nhận bằng thống kê hành
vi trong game thay vì chỉ đặt tên theo cảm tính.

Kết quả dự kiến gồm 6 profile:

| Profile               | Vai trò                                       |
| --------------------- | --------------------------------------------- |
| `rookie_balanced`     | Dễ, dành cho người mới                        |
| `normal_balanced`     | Trung bình                                    |
| `advanced_balanced`   | Khó, cân bằng                                 |
| `advanced_aggressive` | Khó, thiên tấn công                           |
| `advanced_defensive`  | Khó, thiên phòng thủ                          |
| `expert_original`     | Model `selfplay_expert_v10` vòng 2 nguyên bản |

Luồng tổng thể:

```text
Model bất biến
  -> BotProfile (độ khó + thiên hướng hành động)
  -> AIInputSystem
  -> MatchRunner (profile-vs-profile, đổi phía sân)
  -> thống kê lối chơi + ma trận thắng thua + Elo
  -> menu Dễ / Thường / Khó / Chuyên gia
```

## 2. Phạm vi và nguyên tắc

### Làm

- Profile bot dạng cấu hình, tách trục **sức mạnh** khỏi **phong cách**.
- `MatchRunner` hỗ trợ ML-vs-ML với hai profile khác nhau.
- Script đấu vòng tròn, tính Elo, khoảng tin cậy và bảng phong cách.
- Chọn profile bằng cấu hình/môi trường trước, sau đó mới thêm màn hình chọn độ khó.
- Thiết kế đường mở rộng để sau này đề xuất bot theo trình độ người chơi.

### Không làm trong phiên bản đầu

- Không huấn luyện lại model v10 vòng 2.
- Không tự động đổi độ khó giữa trận.
- Không đưa Elo người chơi vào ghép trận trước khi có đủ dữ liệu người-vs-bot.
- Không dùng K-means để đặt phong cách khi mới chỉ có 6 profile.
- Không đổi schema log v1 và không chạm vào holdout.

### Bất biến của model v10 vòng 2

- Không sửa, export lại hoặc ghi đè `Source/AI/Generated/spike_ai_action_random_forest.h`.
- SHA-256 hiện tại của header:
  `1A68D7AFFB2D9A3D9F81A34C7151E50ABB74E600D74224988AD62961D53221BF`.
- `expert_original` giữ nguyên policy hiện tại: act threshold `0.3`, temperature `3.0`, model quyết định nhảy
  với ngưỡng `0.3`, không bỏ đề xuất và hỏi model mỗi frame.
- Luật `safeSpikeMask` và `safeRuleAttack` luôn bật với mọi profile; không làm bot yếu bằng lỗi vô lý.
- Trước và sau khi tham số hoá policy phải chạy cùng bộ seed hồi quy; chế độ game chính với
  `expert_original` phải cho kết quả giống trước.
- Giữ nguyên cả artifact `.joblib`, header và đường policy/RNG legacy của v10. Năm profile mới chỉ đọc
  xác suất của model bất biến qua adapter riêng; không áp modifier vào `expert_original`.
- Arena có chế độ RNG theo trận để so sánh công bằng; kết quả đó là phép đo mới, không được ghi đè hoặc
  coi là tái lập trực tiếp mốc 80.3% điểm trước đây. Baseline legacy được kiểm tra riêng bằng cùng input,
  chuỗi delta, seed, compiler/build và thứ tự gọi như trước khi sửa.

## 3. Thiết kế kỹ thuật

### 3.1. BotProfile phía game

Thêm cấu hình profile độc lập với model:

```cpp
struct BotProfile
{
    BotProfileId id;
    float actThreshold;
    float temperature;
    int decisionIntervalFrames;
    int reactionDelayFrames;
    float landingErrorPx;
    bool modelDecidesJump;
    float modelJumpThreshold;
    float jumpAfterSetProbability;
    ActionWeights actionWeights;
};
```

- `actThreshold`: độ tự tin tối thiểu để bot ra tay.
- `temperature`: mức làm phẳng phân phối khi rút thăm hành động.
- `decisionIntervalFrames`: khoảng cập nhật quyết định của cả ML và luật dự phòng trong profile mới.
- `reactionDelayFrames`: thời gian chờ sau mỗi lần bóng được chạm trước khi cập nhật mục tiêu đón bóng và
  mở quyết định mới; dùng tick mô phỏng 60 Hz, không dùng số lần render.
- `landingErrorPx`: sai số điểm đón bóng theo phân phối đều `[-error,+error]`, rút đúng một lần cho mỗi
  sự kiện chạm bóng; không gây rung vị trí mỗi frame.
- `modelJumpThreshold`/`jumpAfterSetProbability`: mức thành thạo chuỗi Set → Jump → Spike.
- `actionWeights`: thiên hướng Bump, Set và các loại Spike.

Đường chạy của năm profile mới:

1. Khi bóng được chạm, giữ mục tiêu di chuyển cũ trong `reactionDelayFrames`; không chọn cú chạm mới dựa
   trên quỹ đạo mới trong khoảng chờ. Sau đó cập nhật mục tiêu đón với sai số đã rút cho sự kiện này.
2. Mỗi `decisionIntervalFrames` tick, cập nhật mục tiêu và chọn hành động bằng ML hoặc luật dự phòng trên
   cùng quan sát bị giới hạn. Giữa các tick giữ hướng di chuyển; không giữ/lặp intent Jump/Set/Spike cũ.
3. Threshold và trọng số chỉ điều chỉnh đề xuất ML; luật dự phòng chịu cùng lịch quyết định, độ trễ và
   sai số đón bóng. Không được chạy một nhánh đập/đuổi bóng hoàn hảo để bỏ qua giới hạn của profile.
4. Một kế hoạch nhảy đã chọn được vật lý kiểm tra từng tick để chọn lúc nhảy; kế hoạch được huỷ khi mất
   lượt bóng, hết pha hoặc tiếp đất. Cú đập trên không vẫn chịu lịch quyết định của profile mới.
5. Giao bóng khi Reset và kiểm tra luật/cooldown luôn được xử lý để không đứng chờ vô hạn. Mọi intent
   phát ra phải được kiểm tra lại trên state thật ở tick hiện tại; safety mask không bị làm yếu.

Không dùng `proposalDropRate` trong MVP: bỏ đề xuất theo frame khó diễn giải thành phản ứng và vẫn có thể
bị luật dự phòng bù lại. Trọng số phong cách áp dụng sau safety mask và trước rút thăm ở cả hai nhánh chọn
cú đập ML (mặt đất và trên không); không làm sống lại hành động bị loại. Nếu tổng trọng số bằng 0 thì dùng
luật dự phòng chịu cùng giới hạn hoặc không ra tay, ngoại trừ giao bóng bắt buộc.

Thông số khởi đầu để hiệu chỉnh:

| Profile         | Act threshold | Temperature | Khoảng quyết định | Trễ phản ứng | Sai số đón | Cách nhảy              |
| --------------- | ------------: | ----------: | ----------------: | -----------: | ---------: | ---------------------- |
| Rookie          |          0.55 |         5.0 |           3 frame |      9 frame |     ±70 px | Ngẫu nhiên 10% sau Set |
| Normal          |          0.44 |         4.0 |           2 frame |      5 frame |     ±60 px | Model, ngưỡng 0.50     |
| Advanced        |          0.36 |         3.5 |           1 frame |      2 frame |      ±5 px | Model, ngưỡng 0.40     |
| Aggressive      |          0.36 |         3.5 |           1 frame |      2 frame |      ±5 px | Model, ngưỡng 0.40     |
| Defensive       |          0.36 |         3.5 |           1 frame |      2 frame |      ±5 px | Model, ngưỡng 0.40     |
| Expert original |          0.30 |         3.0 |  Legacy mỗi frame |       Legacy |     Legacy | Model, ngưỡng 0.30     |

Trọng số khởi đầu:

- Aggressive: `Bump ×0.75`, `Set ×1.10`, các Spike `×1.35`.
- Defensive: `Bump ×1.50`, `Set ×1.30`, các Spike `×0.75`.
- Các profile còn lại: mọi trọng số `×1.0`.

Các con số trên là ứng viên ban đầu. Chỉ năm profile mới được hiệu chỉnh; `expert_original` bất biến.
Hai profile phong cách khởi đầu cùng tham số năng lực với Advanced, chỉ khác action weight; chưa coi việc
tăng Bump/Set là bằng chứng phòng thủ tốt. Không đặt lại sai số/độ trễ legacy của Expert thành giá trị mới.
Smoke test ngày 07/11: Normal ±20 px bị timeout 9/10 trận trên seed 30100010–30100019; thử ±60 px thì
10/10 trận kết thúc. Rookie ±70 px cũng kết thúc 10/10 trận cùng bộ seed. Ở bản code cuối, cả hai chỉ ghi
19 điểm/10 trận trước bot luật. Đây là chẩn đoán sơ bộ, không chứng minh phân cấp; PR 3 vẫn phải hiệu chỉnh
trên các cặp bot và seed kiểm chứng riêng.

### 3.1a. Khóa đúng artifact khi build/chạy Arena

- Thêm target riêng `ProfileMatchRunner` dùng model v10 ở đường dẫn tường minh. Giữ `MatchRunner` hiện tại
  cho self-play; target mới không đọc/fallback sang `GeneratedAuto` và không chép model vào thư mục đó.
- Trước build, kiểm tra SHA-256 header bằng hash ở mục 2; thiếu file hoặc lệch hash thì dừng với lỗi.
- Sinh metadata build chứa hash model, feature spec, game commit và build ID; exe có lệnh xuất metadata.
  Python đối chiếu metadata của exe với artifact trên đĩa trước khi mở giải để phát hiện exe build cũ.
- Chạy golden test khi khởi động. Mỗi kết quả trận ghi model hash và hash cấu hình profile; thiếu hoặc sai
  metadata thì không tính vào giải. Hash kiểm tra artifact; golden test kiểm tra suy luận.
- Registry cấu hình có một nguồn sự thật, snapshot theo giải; profile Expert khóa cứng về đường legacy,
  từ chối cấu hình ghi đè các tham số của nó.

### 3.2. Tách cấu hình theo hai phía sân

- Bổ sung controller và profile riêng cho sân trái/phải trong `RunMode`.
- Giữ đường chạy legacy làm mặc định để MyGame và vòng self-play hiện tại không đổi hành vi.
- Thêm helper `IsMlControlled(entity)` và `ProfileFor(entity)`; không dựa duy nhất vào `mlAgentEntity` trong
  chế độ Arena.
- Chế độ Arena reset tất cả state/RNG ở đầu mỗi trận (chọn cú, nhảy, sai số đón, giao bóng và mọi nhánh
  dùng random). Không dùng RNG static chung kéo dài qua nhiều trận như hiện tại.
- Sinh stream bằng hàm trộn số nguyên được cố định và test, từ `(match seed, entrant slot, stream kind)`;
  slot A/B đi theo bot khi đổi sân, không đi theo entity trái/phải. Hai bản sao cùng profile dùng hai slot
  khác nhau. Ghi seed gốc và seed từng stream để có thể replay độc lập một trận trong batch.
- Chế độ game chính một bot vẫn giữ chuỗi RNG cũ để bảo vệ hồi quy của `expert_original`.

### 3.3. Giao diện MatchRunner

Bổ sung các tham số, đồng thời giữ nguyên mặc định cũ:

```text
--left-controller rule|ml
--right-controller rule|ml
--left-profile <id>
--right-profile <id>
--result-json <file>
```

Các tham số profile-vs-profile áp dụng cho target `ProfileMatchRunner`; lệnh self-play cũ tiếp tục gọi
`MatchRunner`. `DatasetLogger` phải dùng cùng resolver controller hai phía với runtime để không ghi nhầm
ML thành bot luật; không đổi cột hoặc thứ tự schema.

JSON kết quả mỗi trận phải có: match ID, seed/stream seed, controller/profile hai bên, hash model/config,
build ID, hash giao thức sân, điểm số, số frame và `termination_reason` (`score_limit` hoặc `frame_limit`).
Kiểm tra điểm sau tick cuối trước khi kết luận timeout. Frame limit là trận bị cắt, mặc định tính hòa cho
Elo và báo riêng; lỗi process/log thiếu là trận lỗi cần chạy lại, không tính hòa. Nếu timeout vượt 1% thì
chưa công bố bảng xếp hạng, phải điều tra bế tắc rồi kiểm chứng lại.

Log Arena ghi vào `Logs/arena/`, không trộn vào `Logs/v1` hoặc `Logs/auto` dùng train. Không thêm cột
`profile_id` vào schema v1; profile nằm trong metadata JSON của Arena.

### 3.3a. Điều kiện so sánh Arena và game thật

- Giao thức `arena_v1`: bước cố định 1/60 s; giữ nguyên hình học hiện có (trái 2 m, phải 1.5 m), luật và
  trạng thái khởi tạo. Ghi đầy đủ kích thước, giao bóng đầu, dt và phiên bản giao thức trong manifest.
- Với năm profile mới, sai số đón bóng do profile quyết định giống nhau khi đấu người và đấu bot; không
  cộng thêm `ChaseOffset` ẩn chỉ vì bật `botVsBot`. Expert giữ `ChaseOffset` legacy đúng theo chế độ cũ.
  Sự khác biệt của Expert giữa Arena và người-vs-bot phải được ghi rõ trong báo cáo.
- Chạy cùng profile đấu chính nó cho cả 6 profile, 30 seed đổi sân/profile trên bộ calibration, để đo
  lợi thế vai trò. Không coi lệch dưới 10 điểm phần trăm là điều kiện bắt buộc; công bố kết quả theo từng
  sân và trung bình cân bằng sân. Chênh bất thường cần phân biệt hình học với bug mirror/controller.
- Elo chỉ mô tả giải trên `arena_v1`, không phải Elo người chơi. Headless và game có cửa sổ phải có phép
  replay cùng input/delta để kiểm tra tương đương; MainScene hiện dùng delta render nên không hứa kết quả
  giống headless chỉ bằng cùng seed. Thay đổi timestep game thật là công việc riêng sau khi đánh giá hồi quy.

### 3.4. Công cụ Arena phía Python

Thêm CLI:

```powershell
python -m spike_ai.arena --config configs/bot_arena.yaml --phase smoke
python -m spike_ai.arena --config configs/bot_arena.yaml --phase calibrate
python -m spike_ai.arena --config configs/bot_arena.yaml --phase final
```

- `smoke`: seed `30000000..30000001`, mọi cặp × hai phía sân để kiểm tra pipeline.
- `calibrate`: seed `30100000..30100029`, mọi cặp × hai phía sân (900 trận) và self-match ở mục 3.3a.
  Bao gồm các cặp Rookie–Normal, Normal–Advanced và Advanced–Expert để hiệu chỉnh thang độ khó trực tiếp.
- `final`: 50 seed × 2 phía sân cho mọi cặp profile, lần đầu dùng `31000000..31000049`.
- Với 6 profile, vòng cuối có `15 cặp × 100 trận = 1.500 trận`.
- Mỗi cặp dùng cùng seed khi đổi sân để giảm sai lệch trái/phải.
- Khóa trước manifest chứa seed, profile snapshot/hash, model hash, build ID, luật và lịch trận. Validator
  từ chối bộ seed smoke/calibrate/final giao nhau. Không gọi `train --final`, không đọc holdout người chơi.
- Chỉ chỉnh profile bằng calibration. Nếu final đã được xem rồi còn sửa cấu hình, đánh dấu phiên đó đã
  dùng để phát triển; lần final mới dùng block `31000000 + 1000*r .. +49` với revision `r = 1,2,...` chưa
  chạy trước đó. Không dùng lại seed cũ như một kiểm chứng độc lập, kể cả khi chạy lại đủ 1.500 trận.
- Scheduler lưu kết quả từng trận để resume; chỉ bỏ qua trận có đủ hai kết quả đổi sân, metadata hợp lệ
  và đúng snapshot. Chạy lại một trận phải cho cùng kết quả dù đứng đầu hay cuối batch.

Đầu ra:

- `matches.jsonl`: dữ liệu từng trận.
- `win_matrix.csv`: ma trận thắng–thua.
- `elo.csv`: Elo và khoảng tin cậy.
- `style_metrics.csv`: thống kê hành vi.
- `summary.md`: bảng và nhận xét dùng trong báo cáo.
- `manifest.json`: toàn bộ cấu hình, protocol/build/model hash, seed và phiên bản phép đo.
- `opportunities.jsonl`: các cơ hội nhận bóng/cứu bóng và hành động thật, dùng cho chỉ số phong cách.

Chỉ xóa CSV lớn sau khi đã lưu và xác minh kết quả từng trận, số đếm cơ hội và manifest; `--keep-logs` giữ
toàn bộ CSV. Luôn giữ kết quả đủ để tính lại Elo/chỉ số mà không cần chạy lại giải. Kết quả thô nằm trong
thư mục ignored; báo cáo đã chốt ghi kèm hash snapshot và nguồn dữ liệu trong `reports/results/<ngày>/bot-arena/`.

### 3.5. Elo

- Mọi profile bắt đầu ở 1500, hệ số `K = 24`.
- Thắng = 1, hòa = 0.5, thua = 0.
- Xử lý theo thứ tự cố định: seed → cặp profile → phía sân.
- Sau cùng dịch toàn bộ rating để `expert_original = 1500`.
- Bootstrap 1.000 lần, seed thống kê `42`: lấy mẫu có hoàn lại theo block seed, mỗi block giữ tất cả cặp
  bot và hai trận đổi sân. Tính lại Elo từ 1500 và neo lại Expert trong mỗi mẫu, lấy percentile 2.5/97.5
  làm CI 95%. Các lần block lặp phải được tính nhiều lần, không deduplicate. Win rate và chênh chỉ số cũng
  bootstrap theo block như vậy, không lấy frame hoặc từng lượt sân làm mẫu độc lập.

```text
E_A  = 1 / (1 + 10^((R_B - R_A) / 400))
R_A' = R_A + 24 × (S_A - E_A)
```

Mỗi trận cập nhật cả hai bot đồng thời bằng rating trước trận; `R_B' = R_B + 24 × ((1-S_A)-(1-E_A))`.
Elo cập nhật tuần tự phụ thuộc thứ tự trận: thứ tự chính được cố định trong manifest để tái lập. Chạy thêm
100 thứ tự block được shuffle với RNG seed 43, giữ hai lượt sân trong cùng block; nếu thứ hạng đổi thì
ghi nhóm chưa phân biệt được, không lấy một rating đơn lẻ để khẳng định cấp độ. CI neo Expert là tương đối
với Expert trong giải này, không phải mức kỹ năng tuyệt đối.

Luôn công bố Elo cùng ma trận thắng–thua để thấy quan hệ khắc chế không bắc cầu giữa các phong cách.

### 3.6. Thống kê phong cách

Tái sử dụng và mở rộng `eval_ingame`:

- % điểm thắng, điểm mất/trận và nguyên nhân mất điểm.
- Cú đập trúng/trận và tỉ trọng tấn công.
- Set, Bump, Jump và chuỗi Set→Jump→Spike/trận.
- Phân bố SpikeLight/Medium/Strong.
- Tỉ lệ bỏ lỡ bóng trong vùng và tỉ lệ đứng yên.
- Độ đa dạng cú đập bằng entropy.

Bỏ `AttackScore`/`DefenseScore` và tiêu chí 0.5 độ lệch chuẩn trong MVP. Dùng chỉ số cơ hội với tử/mẫu số
được lưu lại, báo N/A nếu không có mẫu; mọi so sánh phong cách dùng cùng tập đối thủ và trung bình cân bằng
theo đối thủ/phía sân thay vì gộp trận dài lấn át trận ngắn.

Định nghĩa phép đo:

- Một lượt nhận bóng bắt đầu khi đối thủ chạm và bóng sang sân mình, kết thúc khi mình trả sang sân kia,
  đối thủ chạm lại hoặc pha kết thúc. Đánh số lượt để không đếm một quả bóng nhiều lần theo frame.
- Một cơ hội cứu bóng tồn tại nếu có ít nhất một tick bóng còn sống, thuộc lượt nhận và có cú chạm hợp lệ
  trong tầm trên state thật với cooldown cho phép; đây là khả năng hình học/luật, độc lập việc profile có
  quyết định ở tick đó. Thành công khi có cú chạm được simulation chấp nhận trong lượt đó. Báo thêm số
  lượt không vào được tầm để không che lỗi di chuyển bằng mẫu số cơ hội.
- `quick_spike_rate`: số lượt có cú chạm đầu của mình là Spike / số lượt có ít nhất một cơ hội Spike hợp
  lệ trước cú chạm đầu. `set_jump_spike_rate`: lượt hoàn thành chuỗi Set→Jump→Spike được game chấp nhận /
  lượt có ít nhất một cơ hội Set hợp lệ trước cú chạm đầu; mỗi lượt tối đa một chuỗi.
- `save_success_rate`: lượt cứu thành công / lượt có cơ hội cứu. `receive_success_rate`: lượt có chạm hợp
  lệ / mọi lượt nhận bóng, bao gồm những lượt không vào được tầm. Báo Bump/Set trên tổng cú chạm hợp lệ,
  không diễn giải đếm Bump nhiều là phòng thủ tốt.
- Entropy Spike dùng tỉ lệ ba loại cú đập trúng: `-sum(p*log2(p))/log2(3)`, bỏ hạng p=0; không có cú đập
  thì N/A. Điểm/trận, hành động/trận chỉ là chỉ số phụ.

CSV hiện ghi sau một phần xử lý intent nên không đủ để suy ra toàn bộ cơ hội trước quyết định. Thêm bộ
quan sát read-only ở tick trước sinh intent, đánh giá vùng detect/cooldown/khả năng cú đập trên state thật,
và xác nhận cú chạm sau simulation. Ghi sự kiện cơ hội vào sidecar Arena; không đổi schema v1, không dùng
state sau cú đánh để gán ngược cơ hội. Logger/observer không được tiêu thụ RNG hoặc làm thay đổi state.

Hai nhãn Aggressive/Defensive là giả thuyết cần kiểm chứng. Chỉ xác nhận tấn công nếu quick-spike rate
hoặc tỉ trọng Spike tăng với CI chênh lệch loại 0; chỉ xác nhận phòng thủ nếu save/receive-success tăng
với CI chênh lệch loại 0 so với Advanced trên cùng đối thủ/sân. Nếu Defensive chỉ dùng Bump/Set nhiều hơn,
đổi nhãn thành thiên đỡ/chuyền, không tuyên bố phòng thủ tốt hơn. Không phân cụm K-means ở MVP.

## 4. Các bước triển khai

### PR 1 — Runtime profile ở repo game

- [x] Ghi baseline v10 và bộ seed hồi quy trước khi sửa.
- [x] Thêm `BotProfile`, registry 6 profile và validation tham số.
- [x] Tham số hoá threshold, temperature, nhảy, phản ứng/sai số đón và lịch quyết định chung ML/luật dự phòng.
- [x] Giữ đường chạy legacy và bảo đảm `expert_original` không đổi qua ba log cùng seed.
- [x] Cho phép chọn bằng `SPIKE_BOT_PROFILE=<id>` và log profile đang dùng.
- [x] Test cấu hình/lịch và test tích hợp luật dự phòng, cooldown, giao bóng, safety PASS; golden test C++ PASS.

Đã triển khai trong workspace, chưa commit/tạo PR. Lịch profile tích lũy `delta` thành tick 60 Hz; vòng vật lý
game hiện vẫn dùng `delta` render, nên chưa khẳng định game có fixed-step toàn cục. Test log smoke kiểm 5
profile trên seed 30100001; các profile/nhãn vẫn là thử nghiệm, không phải kết quả đánh giá Elo.

### PR 2 — Arena ở repo game

- [ ] Controller/profile riêng cho hai phía sân.
- [ ] Thêm ProfileMatchRunner khóa đúng hash v10, metadata exe và từ chối GeneratedAuto.
- [ ] Reset RNG/state độc lập từng trận, giữ slot A/B khi đổi sân.
- [ ] Hỗ trợ ML-vs-ML, JSON kết quả/termination_reason và observer cơ hội trước quyết định.
- [ ] Chốt arena_v1, self-match/đổi sân, kiểm tra chênh Arena và game có cửa sổ.
- [ ] Test chế độ cũ, ML-vs-ML, sai model/build và replay một trận độc lập.

### PR 3 — Đấu giải và phân tích ở repo AI

- [ ] Thêm `configs/bot_arena.yaml` và validation.
- [ ] Viết scheduler mọi cặp, seed đối xứng và hai phía sân.
- [ ] Tính Elo, bootstrap, ma trận thắng–thua và thống kê phong cách.
- [ ] Chạy smoke; sau đó chạy calibrate và hiệu chỉnh năm profile mới.
- [ ] Đóng băng manifest rồi chạy final 1.500 trận trên bộ seed độc lập chưa dùng.
- [ ] Xuất báo cáo đã chốt vào `reports/results/`.

### PR 4 — Chọn độ khó trong game

- [ ] Khi profile đã được chốt, thêm màn hình chọn trước `MainScene`.
- [ ] Ánh xạ `Dễ → rookie`, `Thường → normal`, `Khó → advanced`, `Chuyên gia → expert_original`.
- [ ] Mục Tùy chọn cho phép chọn Aggressive hoặc Defensive.
- [ ] Phiên bản đầu chỉ giữ lựa chọn trong phiên chơi; không tự đổi giữa trận.
- [ ] Chơi tay ít nhất 3 trận/profile để smoke test UI; thực hiện pilot người chơi riêng ở mục 6.

### Giai đoạn sau — Đề xuất đối thủ theo người chơi

- Chỉ bắt đầu sau khi có đủ dữ liệu người-vs-bot.
- Sau ít nhất 5 trận xếp hạng, ước lượng Elo người chơi và đề xuất bot gần nhất.
- Chỉ đề xuất, không ép; người chơi luôn có thể tự chọn.
- Chỉ cập nhật đề xuất sau một nhóm trận, không đổi sau từng điểm hoặc từng trận đơn.

## 5. Hiệu chỉnh và tiêu chí chốt

Thứ tự hiệu chỉnh cố định:

1. `reactionDelayFrames` và `landingErrorPx` (cùng giới hạn cho ML và luật dự phòng).
2. `decisionIntervalFrames`.
3. `actThreshold` và temperature.
4. Ngưỡng/xác suất nhảy.
5. Trọng số phong cách.

Nếu hai cấu hình chưa phân biệt được, chọn cấu hình ít sai số ngẫu nhiên hơn và ít thay đổi so với cấu
hình khởi đầu hơn. Không sửa Expert hoặc tăng quyền nhân vật để ép kết quả.

Không đặt dải Elo tuyệt đối 1100/1200/... làm đích hiệu chỉnh. Các cấp độ là giả thuyết; Elo là kết quả đo
trên giao thức đã khóa. Với hai profile phong cách, báo độ chênh sức mạnh với Advanced; chỉ xếp chung mức
Khó khi CI win rate đối đầu trực tiếp nằm trong [0.35,0.65], nếu không tạm để mục bot thử nghiệm.

Điều kiện chốt:

- Ba cặp cấp độ liền kề (Expert/Advanced, Advanced/Normal, Normal/Rookie): điểm trận trung bình của bot
  mạnh (thắng=1, hòa=0.5) ít nhất 0.60 và CI 95% có cận dưới >0.50 trên bộ final cân bằng sân. Nếu không
  đạt, ghi chưa phân biệt được cấp độ; không ép Elo hay sửa v10 để giữ danh xưng mạnh nhất.
- Profile mới thắng Expert không phải bug tự động: công bố đúng kết quả, giữ nguyên Expert làm bot chuẩn;
  sửa nhãn cấp độ của profile mới trong phiên kế tiếp nếu cần, không sửa artifact/policy Expert.
- Phong cách đạt tiêu chí cơ hội/CI ở mục 3.6; không ép mọi giả thuyết phong cách phải thành công.
- Timeout dưới 1%; công bố self-match và kết quả theo sân, điều tra bug mirror trước khi xếp hạng.
- Chạy lại cùng seed cho cùng kết quả.

Nếu final không đủ bằng chứng thì bàn giao là chưa đạt/chưa đủ dữ liệu. Mọi sửa profile sau khi xem final
phải quay lại calibration và dùng revision seed final mới ở mục 3.4; không chỉ chạy lại bộ seed cũ.

## 6. Kiểm chứng

### Tự động — repo game

- Parse/validation đầy đủ cho mọi profile.
- Ánh xạ profile đúng theo phía sân.
- Trọng số không vượt qua safety mask.
- `expert_original` đúng tham số và hash v10 không đổi.
- ML trả None hoặc luôn không đủ ngưỡng: Rookie vẫn chịu trễ/sai số/lịch cập nhật ở nhánh luật dự phòng.
- Không lặp intent cũ; xử lý hết pha/đổi lượt/cooldown/giao bóng, và hai nhánh chọn cú đập cùng dùng profile.
- Sai/mất model, exe build cũ và metadata không khớp bị từ chối; observer không đổi state hoặc RNG.
- CLI cũ của MatchRunner vẫn hoạt động.
- ML-vs-ML chạy được, timeout thành hòa, cùng seed tái lập được.
- Golden test model C++ và build `MyGame`/`MatchRunner` PASS.

### Tự động — repo AI

- Scheduler sinh đủ mọi cặp × hai phía sân, không trùng trận.
- Công thức Elo đúng với thắng/thua/hòa.
- Bootstrap tái lập bằng seed 42.
- Bootstrap giữ block seed và hai lượt sân, tính lặp đúng; cập nhật Elo hai phía từ rating trước trận.
- Bộ seed không giao nhau, revision mới không tái sử dụng final đã xem; resume kiểm tra hash manifest.
- Replay trận trong batch bằng chạy riêng; kiểm tra frame cuối đạt điểm không bị ghi nhầm timeout.
- Tổng hợp thống kê đúng từ nhiều log.
- Test cơ hội có/không chạm, không vào tầm, chuỗi bị đứt, mẫu số 0 và entropy không có cú đập.
- Lỗi rõ khi thiếu profile, trùng ID hoặc tham số ngoài phạm vi.
- `scripts/check.ps1` PASS ở lần chạy cuối.

### Kiểm tra tay

- Chơi ít nhất 3 trận với mỗi profile sau khi hiệu chỉnh.
- Bot dễ yếu tự nhiên, không cố tình phạm luật hoặc đánh ra ngoài.
- Người quan sát nhận ra được xu hướng tấn công/phòng thủ.
- Game chính mặc định vẫn dùng v10 vòng 2 như trước.

### Pilot người chơi trước khi khẳng định độ khó sản phẩm

- Tối thiểu 9 người: 3 mới tập, 3 chơi thường, 3 chơi tốt; nhóm được xác định trước bằng tự khai và một
  bài làm quen chung. Mỗi người chơi 2 trận với mỗi bot ở bốn cấp độ (8 trận/người), đảo thứ tự profile
  có seed cố định, nghỉ giữa phiên; ẩn tên cấp độ để giảm thiên kiến.
- Tách log khỏi dữ liệu train và xin đồng ý dùng dữ liệu. Ghi nhóm, profile, kết quả, nhận xét độ khó,
  công bằng và thú vị theo thang 1–5; công bố số người, số trận và kết quả theo nhóm.
- Pilot xác nhận người mới có thể chơi với Rookie và người chơi tốt có thử thách ở bot cao hơn; kết quả
  bot-vs-bot chỉ chứng minh sức mạnh tương đối trong Arena. Nếu cảm nhận không phù hợp, giữ nhãn thử nghiệm
  và quay lại hiệu chỉnh profile mới; không tuyên bố phục vụ người chơi đẳng cấp chỉ từ Elo bot.
- Đây là pilot khả dụng, chưa phải nghiên cứu đại diện hay dữ liệu đủ cho ghép trận tự động. Ba trận chơi
  tay của tác giả chỉ là smoke test, không thay cho pilot.

## 7. Tài liệu và bàn giao

- Tạo ADR về việc tách sức mạnh, phong cách và model v10 bất biến.
- Cập nhật `PLAN.md`, `docs/integration.md`, `README.md`, `WORKLOG.md` và `reports/experiments.md` khi có
  kết quả thực tế.
- Không commit log Arena, model, export tạm hoặc dữ liệu thô.
- Khi hoàn thành: điền tổng kết bên dưới và chuyển nguyên file sang `docs/plans/completed/`.

## 8. Nhật ký tiến độ

| Thời gian  | Nội dung                      | Quyết định / vướng mắc                                                                                                                                                                                                                                                                                                                                                                      |
| ---------- | ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 2026-11-07 | Tạo kế hoạch chi tiết         | V10 vòng 2 bất biến; profile là lớp policy bên ngoài                                                                                                                                                                                                                                                                                                                                        |
| 2026-11-07 | Sửa theo review 6 vấn đề      | Giới hạn cả ML/luật; khóa artifact Arena; giao thức sân; seed độc lập/bootstrap block; chỉ số cơ hội; bỏ đích Elo cảm tính và thêm pilot người chơi                                                                                                                                                                                                                                         |
| 2026-11-07 | Triển khai PR 1 tại workspace | Golden test và 3 log v10 khớp; test profile/runtime PASS; sai số Rookie/Normal tạm điều chỉnh để giảm timeout; PR 2–4 chưa làm                                                                                                                                                                                                                                                              |
| 2026-11-30 | Rà soát tiến độ hai repo      | Repo game (`Unity`, chưa commit): xong PR 1 (`BotProfile.h`, `ProfileTiming.h`, `AIInputSystem`, `RunMode`, `MatchRunner`, test). Repo AI (`develop`, chưa commit): mới có tài liệu (plan, ADR-016, `PLAN.md`, `WORKLOG.md`, `integration.md`), chưa có code PR 3 (`spike_ai.arena`, `configs/bot_arena.yaml`, Elo). Tiếp theo: chốt/commit PR 1 và làm PR 2 ở repo game trước khi làm PR 3 |

## 9. Tổng kết

> Chỉ điền khi Completed hoặc Cancelled.

- **Kết quả thực tế:**
- **Khác so với dự kiến:**
- **Lệnh kiểm chứng đã chạy và kết quả:**
- **Việc tiếp theo:**
