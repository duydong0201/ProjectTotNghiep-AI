"""4 bot (sân phải, như game) gặp bot luật / chuyên gia (sân trái).

Mỗi điểm được phân loại theo frame NGAY TRƯỚC khi tỉ số đổi: ai chạm bóng cuối (rally_last_touch:
0 = trái, 3 = phải), cú gì (rally_last_touch_kind, enum ActionState), bóng ở đâu (ball_x so với lưới 1370,
biên cuối 650 / 2090). Mọi cú chạm của bot được đếm và gắn kết cục của pha bóng mà cú đó là cú cuối.

    python scripts/measure_bots.py --matches 240 --json reports/results/2026-12-15/bots_vs_rule_expert.json
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

AI = Path("F:/DoAnTotNghiep/ProjectTotNghiep-AI")
sys.path.insert(0, str(AI / "src"))
from spike_ai.skill_sim import BOTS, GAME_ARGS, MATCH_RE, RUNNER  # noqa: E402

bots = dict(BOTS)
bots["expert"] = (AI / "models/expert_core_v1_k6s2_20261215/spike_ai_action_random_forest.bin", None)
LEVELS = ["easy", "medium", "hard", "expert"]
NET, LBASE, RBASE = 1370.0, 650.0, 2090.0
KIND = {
    1: "Jump",
    2: "Spike",
    3: "Slide",
    4: "Serve",
    5: "Bump",
    6: "Set",
    7: "SpikeLight",
    8: "SpikeMedium",
    9: "SpikeStrong",
}
COLS = [
    "frame",
    "rally_last_touch",
    "rally_touch_count",
    "rally_last_touch_kind",
    "score_left",
    "score_right",
    "ball_x",
    "o_airborne",
    "p_airborne",
]


def shot_name(kind: int, airborne: int) -> str:
    k = KIND.get(kind, str(kind))
    if kind in (7, 8, 9):
        k += "(khong)" if airborne else "(dat)"
    return k


def analyse(csv: Path) -> dict:
    d = pd.read_csv(csv, usecols=COLS)
    lt, kd, tc = d.rally_last_touch.to_numpy(), d.rally_last_touch_kind.to_numpy(), d.rally_touch_count.to_numpy()
    sl, sr, bx = d.score_left.to_numpy(), d.score_right.to_numpy(), d.ball_x.to_numpy()
    oa, pa = d.o_airborne.to_numpy(), d.p_airborne.to_numpy()
    # mỗi lần bộ (người chạm, số chạm, loại cú) đổi sang người chạm 0/3 = một cú chạm mới
    key = lt * 10000 + tc * 100 + kd
    new = np.r_[True, key[1:] != key[:-1]] & np.isin(lt, (0, 3))
    pts = np.flatnonzero((np.diff(sl) > 0) | (np.diff(sr) > 0))  # frame i: trước khi điểm đổi
    out = dict(
        points=[],
        bot_touches=Counter(),
        bot_touch_end=Counter(),
        opp_touches=Counter(),
        rallies_touches=[],
        score=(int(sl[-1]), int(sr[-1])),
        frames=len(d),
    )
    touch_idx = np.flatnonzero(new)
    start = 0
    for i in pts:
        bot_won = sr[i + 1] > sr[i]
        last = int(lt[i])
        side = "bot" if last == 3 else ("doi thu" if last == 0 else "khong ai")
        tids = touch_idx[(touch_idx >= start) & (touch_idx <= i)]
        tl = tids[-1] if len(tids) else i  # frame của cú chạm cuối: trạng thái nhảy lúc chạm
        shot = shot_name(int(kd[i]), int(oa[tl] if last == 3 else pa[tl]))
        x = bx[i]
        where = "ngoai" if (x < LBASE or x > RBASE) else ("san trai" if x < NET else "san phai")
        # cú cuối của bot trong pha này (dù ai chạm cuối) — để biết cú nào ép đối thủ mắc lỗi
        bot_t = [t for t in tids if lt[t] == 3]
        bot_last = shot_name(int(kd[bot_t[-1]]), int(oa[bot_t[-1]])) if bot_t else "-"
        out["points"].append(dict(bot_won=bool(bot_won), last=side, shot=shot, where=where, bot_last=bot_last))
        for t in tids:
            name = shot_name(int(kd[t]), int(oa[t] if lt[t] == 3 else pa[t]))
            (out["bot_touches"] if lt[t] == 3 else out["opp_touches"])[name] += 1
        if last == 3:
            out["bot_touch_end"][(shot, "ghi" if bot_won else "mat")] += 1
        out["rallies_touches"].append(len(tids))
        start = i + 1
    return out


def run(level, left_expert, seed, n, work):
    model, profile = bots[level]
    env = {k: v for k, v in os.environ.items() if not k.startswith("SPIKE_")}
    env["SPIKE_MODEL_FILE"] = str(model)
    if profile:
        env["SPIKE_BOT_PROFILE"] = profile
    o = work / f"{level}_{left_expert}_{seed}"
    cmd = [
        str(RUNNER),
        "--out",
        str(o),
        "--matches",
        str(n),
        "--max-frames",
        "54000",
        "--seed",
        str(seed),
        "--tag",
        level,
        "--left-expert",
        str(left_expert),
        *GAME_ARGS,
    ]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True, env=env)
    scores = [(int(m.group(1)), int(m.group(2))) for m in map(MATCH_RE.match, p.stdout.splitlines()) if m]
    files = sorted(o.glob("*.csv"))
    assert len(scores) == n == len(files), (level, left_expert, seed, len(scores), len(files))
    res = [analyse(f) for f in files]
    shutil.rmtree(o, ignore_errors=True)
    return scores, res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--matches", type=int, default=240)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--seed", type=int, default=9_500_000)
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    work = Path(tempfile.mkdtemp(prefix="shot_"))
    per = a.matches // a.workers
    rng = np.random.default_rng(0)
    report = {}
    try:
        with ThreadPoolExecutor(a.workers) as pool:
            fut = {
                (lv, ex): [pool.submit(run, lv, ex, a.seed + i * 10_000, per, work) for i in range(a.workers)]
                for ex in (0, 1)
                for lv in LEVELS
            }
            for (lv, ex), fs in fut.items():
                scores, res = [], []
                for f in fs:
                    s, r = f.result()
                    scores += s
                    res += r
                arr = np.array(scores)
                L, R = arr[:, 0], arr[:, 1]
                finished = int(((L == 15) | (R == 15)).sum())
                idx = rng.integers(0, len(arr), (4000, len(arr)))
                win_ci = np.percentile((R[idx] > L[idx]).mean(1), [2.5, 97.5]).tolist()
                share_ci = np.percentile(R[idx].sum(1) / (R[idx].sum(1) + L[idx].sum(1)), [2.5, 97.5]).tolist()
                pts = [p for r in res for p in r["points"]]
                won = Counter((p["last"], p["shot"], p["where"]) for p in pts if p["bot_won"])
                lost = Counter((p["last"], p["shot"], p["where"]) for p in pts if not p["bot_won"])
                forced = Counter(p["bot_last"] for p in pts if p["bot_won"] and p["last"] == "doi thu")
                bt, bend, ot = Counter(), Counter(), Counter()
                for r in res:
                    bt.update(r["bot_touches"])
                    bend.update(r["bot_touch_end"])
                    ot.update(r["opp_touches"])
                eff = {k: dict(dung=bt[k], ghi=bend[(k, "ghi")], loi=bend[(k, "mat")]) for k in bt}
                rec = dict(
                    matches=len(arr),
                    finished=finished,
                    wins=int((R > L).sum()),
                    win_rate=float((R > L).mean()),
                    win_ci=win_ci,
                    points_bot=int(R.sum()),
                    points_opp=int(L.sum()),
                    share=float(R.sum() / arr.sum()),
                    share_ci=share_ci,
                    avg_score=[float(R.mean()), float(L.mean())],
                    frames_per_match=float(np.mean([r["frames"] for r in res])),
                    touches_per_rally=float(np.mean([t for r in res for t in r["rallies_touches"]])),
                    won={" | ".join(k): v for k, v in won.most_common()},
                    lost={" | ".join(k): v for k, v in lost.most_common()},
                    forced_by_bot_shot=dict(forced.most_common()),
                    bot_shot_eff=dict(sorted(eff.items(), key=lambda kv: -kv[1]["dung"])),
                    opp_touches=dict(ot.most_common()),
                )
                opp = "chuyen gia" if ex else "bot luat"
                report[f"{lv} vs {opp}"] = rec
                print(
                    f"\n=== {lv} vs {opp}: {rec['matches']} tran ({finished} tran xong toi 15), thang "
                    f"{rec['wins']} = {rec['win_rate']:.1%} [{win_ci[0]:.1%};{win_ci[1]:.1%}], diem "
                    f"{rec['points_bot']}-{rec['points_opp']} = {rec['share']:.1%} "
                    f"[{share_ci[0]:.1%};{share_ci[1]:.1%}]"
                    f", TB {rec['avg_score'][0]:.1f}-{rec['avg_score'][1]:.1f}, "
                    f"{rec['touches_per_rally']:.1f} cham/pha",
                    flush=True,
                )
                tot_w, tot_l = sum(won.values()), sum(lost.values())
                print(
                    f"  GHI ({tot_w}):", "; ".join(f"{k} {v} ({v / max(tot_w, 1):.0%})" for k, v in won.most_common(8))
                )
                print(
                    f"  MAT ({tot_l}):", "; ".join(f"{k} {v} ({v / max(tot_l, 1):.0%})" for k, v in lost.most_common(8))
                )
                print("  cu cua bot ep doi thu loi:", dict(forced.most_common(6)))
                print(
                    "  hieu qua cu bot (dung/ghi/loi):",
                    "; ".join(
                        f"{k} {e['dung']}/{e['ghi']}/{e['loi']}" for k, e in list(rec["bot_shot_eff"].items())[:9]
                    ),
                )
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if a.json:
        a.json.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
