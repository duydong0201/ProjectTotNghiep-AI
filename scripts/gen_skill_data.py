"""Sinh dữ liệu cho model đánh giá người chơi bằng người chơi giả lập (plan 2026-12-13, bước 2).

    python scripts/gen_skill_data.py --players 600 --out data/skill/sim_players_v1.csv

Mỗi người chơi giả lập (tham số kỹ năng rút theo seed, xem spike_ai.skill_sim):
  1. chơi 1 TRẬN XẾP HẠNG với bot Medium -> log -> vector chỉ số kỹ năng (đầu vào model);
  2. chơi --label-matches trận với MỖI mức Easy / Medium / Hard -> % điểm từng mức;
     nhãn = mức có % điểm gần 50% nhất (spike_ai.player_skill.label_from_points).
Seed các trận xếp hạng và trận gán nhãn khác nhau (không dùng lại trận xếp hạng để gán nhãn).
"""

from __future__ import annotations

import argparse
import shutil
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from spike_ai.data import load_match  # noqa: E402
from spike_ai.player_skill import label_from_points, skill_features  # noqa: E402
from spike_ai.skill_sim import LEVELS, run, sample_player  # noqa: E402

SEED_BASE = 6_000_000  # dải seed riêng cho dữ liệu đánh giá (không trùng seed train/đo bot)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--players", type=int, default=600)
    ap.add_argument("--label-matches", type=int, default=4)
    ap.add_argument("--seed", type=int, default=20261214)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--out", default="data/skill/sim_players_v1.csv")
    args = ap.parse_args()

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="skill_", dir=out.parent))
    rng = np.random.default_rng(args.seed)
    players = [sample_player(pid, rng) for pid in range(args.players)]
    for p in players:
        (work / f"p{p.pid}.txt").write_text(p.profile_text(), encoding="utf-8")

    def placement(p):
        d = work / f"place_{p.pid}"
        res = run(work / f"p{p.pid}.txt", p.expert, "medium", SEED_BASE + p.pid * 100, 1, d)
        logs = sorted(d.glob("*.csv"))
        df, _ = load_match(logs[0])
        feats = skill_features(df)
        shutil.rmtree(d, ignore_errors=True)
        return p.pid, feats, res[0]

    def labelling(job):
        p, k, level = job
        d = work / f"lab_{p.pid}_{level}"
        res = run(
            work / f"p{p.pid}.txt", p.expert, level, SEED_BASE + p.pid * 100 + 10 * (k + 1), args.label_matches, d
        )
        shutil.rmtree(d, ignore_errors=True)
        won = sum(a for a, _ in res)
        total = sum(a + b for a, b in res)
        return p.pid, level, won / total if total else 0.5

    t0 = time.time()
    with ThreadPoolExecutor(args.workers) as pool:
        placed = {pid: (f, s) for pid, f, s in pool.map(placement, players)}
        print(f"trận xếp hạng xong: {len(placed)} người, {time.time() - t0:.0f} s", flush=True)
        jobs = [(p, k, lv) for p in players for k, lv in enumerate(LEVELS)]
        pcts: dict[int, dict[str, float]] = {}
        for pid, lv, pct in pool.map(labelling, jobs):
            pcts.setdefault(pid, {})[lv] = pct
    print(f"trận gán nhãn xong: {time.time() - t0:.0f} s", flush=True)

    rows = []
    for p in players:
        feats, score = placed[p.pid]
        row = {**{f"param_{k}": v for k, v in p.as_dict().items() if k != "pid"}, "pid": p.pid}
        row.update(feats)
        row["placement_score"] = f"{score[0]}-{score[1]}"
        row.update({f"pct_vs_{lv}": pcts[p.pid][lv] for lv in LEVELS})
        row["label"] = label_from_points(pcts[p.pid])
        rows.append(row)
    pd.DataFrame(rows).to_csv(out, index=False)
    shutil.rmtree(work, ignore_errors=True)
    print(f"ghi {out}: {len(rows)} người, nhãn {pd.Series([r['label'] for r in rows]).value_counts().to_dict()}")


if __name__ == "__main__":
    main()
