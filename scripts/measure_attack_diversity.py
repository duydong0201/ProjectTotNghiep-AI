"""Độ đa dạng cú tấn công (cú đập) của bot (sân phải) khi gặp bot luật (sân trái).

Mỗi cú đập = lần rally_last_touch đổi sang 3 (bot) với rally_last_touch_kind 7/8/9 (Light/Medium/Strong),
tách đập trên không / dưới đất theo o_airborne lúc chạm. Ở frame chạm, game đã tính sẵn
ball_landing_x (điểm rơi dự kiến) và ball_speed (vận tốc ngang).

Chỉ số đa dạng:
- entropy chuẩn hoá H/log(K) của phân bố loại cú (0 = chỉ 1 loại, 1 = đều tuyệt đối), K = 6 loại;
- số loại cú hiệu dụng exp(H) (dùng "như thể" bao nhiêu loại đều nhau);
- tương tự cho vùng rơi (sâu / giữa / sát lưới / ngoài / không qua lưới) và cặp loại cú x vùng rơi (K = 30);
- tỉ lệ lặp: cú đập liền sau (cùng trận) cùng loại với cú trước -> càng cao càng dễ đoán.

    python scripts/measure_attack_diversity.py --matches 240 --json reports/results/2026-12-16/attack_diversity.json
"""

import argparse
import json
import math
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
NET, LBASE = 1370.0, 650.0
SHOTS = [f"{k}({a})" for k in ("SpikeLight", "SpikeMedium", "SpikeStrong") for a in ("khong", "dat")]
ZONES = ["sau", "giua", "sat luoi", "ngoai", "khong qua luoi"]
COLS = [
    "rally_last_touch",
    "rally_touch_count",
    "rally_last_touch_kind",
    "score_left",
    "score_right",
    "o_airborne",
    "ball_speed",
    "ball_landing_x",
]
KN = {7: "SpikeLight", 8: "SpikeMedium", 9: "SpikeStrong"}


def zone(x: float) -> str:
    if x >= NET:
        return "khong qua luoi"  # bóng rơi lại sân của bot
    if x < LBASE:
        return "ngoai"
    third = (NET - LBASE) / 3
    return "sau" if x < LBASE + third else ("giua" if x < LBASE + 2 * third else "sat luoi")


def analyse(csv: Path) -> list[dict]:
    d = pd.read_csv(csv, usecols=COLS)
    lt, kd, tc = d.rally_last_touch.to_numpy(), d.rally_last_touch_kind.to_numpy(), d.rally_touch_count.to_numpy()
    sl, sr = d.score_left.to_numpy(), d.score_right.to_numpy()
    key = lt * 10000 + tc * 100 + kd
    new = np.r_[True, key[1:] != key[:-1]]
    pts = np.flatnonzero((np.diff(sl) > 0) | (np.diff(sr) > 0))
    out = []
    for t in np.flatnonzero(new & (lt == 3) & np.isin(kd, (7, 8, 9))):
        # điểm kết thúc pha bóng chứa cú này: bot ghi trực tiếp nếu không ai chạm thêm và bot được điểm
        after = pts[pts >= t]
        direct = False
        if len(after):
            i = after[0]
            later = np.flatnonzero(new[t + 1 : i + 1] & np.isin(lt[t + 1 : i + 1], (0, 3)))
            direct = bool(sr[i + 1] > sr[i]) and len(later) == 0
        lx = float(d.ball_landing_x.iat[t])
        out.append(
            dict(
                shot=f"{KN[int(kd[t])]}({'khong' if d.o_airborne.iat[t] else 'dat'})",
                zone=zone(lx),
                land=lx,
                speed=abs(float(d.ball_speed.iat[t])),
                direct=direct,
            )
        )
    return out


def run(level, seed, n, work):
    model, profile = bots[level]
    env = {k: v for k, v in os.environ.items() if not k.startswith("SPIKE_")}
    env["SPIKE_MODEL_FILE"] = str(model)
    if profile:
        env["SPIKE_BOT_PROFILE"] = profile
    o = work / f"{level}_{seed}"
    cmd = [str(RUNNER), "--out", str(o), "--matches", str(n), "--max-frames", "54000", "--seed", str(seed)]
    cmd += ["--tag", level, "--left-expert", "0", *GAME_ARGS]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True, env=env)
    n_ok = sum(1 for m in map(MATCH_RE.match, p.stdout.splitlines()) if m)
    files = sorted(o.glob("*.csv"))
    assert n_ok == n == len(files), (level, seed, n_ok, len(files))
    res = [analyse(f) for f in files]
    shutil.rmtree(o, ignore_errors=True)
    return res


def entropy(c: Counter, k: int) -> tuple[float, float]:
    tot = sum(c.values())
    if not tot:
        return 0.0, 0.0
    h = -sum(v / tot * math.log(v / tot) for v in c.values() if v)
    return h / math.log(k), math.exp(h)


def summarise(matches: list[list[dict]]) -> dict:
    allsp = [s for m in matches for s in m]
    shots, zones = Counter(s["shot"] for s in allsp), Counter(s["zone"] for s in allsp)
    joint = Counter((s["shot"], s["zone"]) for s in allsp)
    rep = [a["shot"] == b["shot"] for m in matches for a, b in zip(m, m[1:], strict=False)]
    per = {}
    for sh in SHOTS:
        ss = [s for s in allsp if s["shot"] == sh]
        if not ss:
            continue
        lands = np.array([s["land"] for s in ss])
        per[sh] = dict(
            n=len(ss),
            share=len(ss) / len(allsp),
            direct_rate=float(np.mean([s["direct"] for s in ss])),
            speed=float(np.mean([s["speed"] for s in ss])),
            land_mean=float(lands.mean()),
            land_std=float(lands.std()),
            zones=dict(Counter(s["zone"] for s in ss)),
        )
    hs, es = entropy(shots, len(SHOTS))
    hz, ez = entropy(zones, len(ZONES))
    hj, ej = entropy(joint, len(SHOTS) * len(ZONES))
    lands = np.array([s["land"] for s in allsp]) if allsp else np.zeros(1)
    return dict(
        matches=len(matches),
        spikes=len(allsp),
        spikes_per_match=len(allsp) / max(1, len(matches)),
        shot_entropy=hs,
        shot_effective=es,
        zone_entropy=hz,
        zone_effective=ez,
        joint_entropy=hj,
        joint_effective=ej,
        repeat_rate=float(np.mean(rep)) if rep else 0.0,
        land_std=float(lands.std()),
        direct_rate=float(np.mean([s["direct"] for s in allsp])) if allsp else 0.0,
        zones=dict(zones),
        shots=per,
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--matches", type=int, default=240)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--seed", type=int, default=9_500_000)
    ap.add_argument("--levels", default="easy,medium,hard,expert")
    ap.add_argument("--json", type=Path)
    a = ap.parse_args()
    per = max(1, a.matches // a.workers)
    work = Path(tempfile.mkdtemp(prefix="atkdiv_"))
    out = {}
    with ThreadPoolExecutor(a.workers) as ex:
        for lv in a.levels.split(","):
            futs = [ex.submit(run, lv, a.seed + i * 10_000, per, work) for i in range(a.matches // per)]
            ms = [m for f in futs for m in f.result()]
            r = out[lv] = summarise(ms)
            print(
                f"\n== {lv}: {r['matches']} tran, {r['spikes']} cu dap ({r['spikes_per_match']:.1f}/tran), "
                f"entropy loai {r['shot_entropy']:.2f} (~{r['shot_effective']:.1f} loai), "
                f"vung {r['zone_entropy']:.2f} (~{r['zone_effective']:.1f}), "
                f"loai x vung {r['joint_entropy']:.2f} (~{r['joint_effective']:.1f}/30), "
                f"lap {r['repeat_rate']:.1%}, ghi truc tiep {r['direct_rate']:.1%}"
            )
            for sh, s in sorted(r["shots"].items(), key=lambda t: -t[1]["n"]):
                zs = " ".join(f"{z}={s['zones'].get(z, 0) / s['n']:.0%}" for z in ZONES)
                print(
                    f"   {sh:20s} {s['n']:6d} {s['share']:6.1%}  ghi {s['direct_rate']:5.1%}  "
                    f"toc do {s['speed']:5.1f}  roi {s['land_mean']:6.0f}+-{s['land_std']:4.0f}  {zs}"
                )
    shutil.rmtree(work, ignore_errors=True)
    if a.json:
        a.json.parent.mkdir(parents=True, exist_ok=True)
        a.json.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
