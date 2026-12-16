"""Đo M1 (plan 2026-12-13): ba mức bot Easy / Medium / Hard có tách bạch không.

Mỗi cặp (mạnh, yếu) đấu ở CẢ HAI chiều sân với cùng dãy seed:
- sân trái: `--left-model` + `--left-profile-file` (profile của mức đó viết ra file, giống hệt profile dựng sẵn
  trong `BotProfile.h`);
- sân phải: `SPIKE_MODEL_FILE` + `SPIKE_BOT_PROFILE` như game thật.
Cài đặt như MyGame (`--ml-quick-spike 0.5`), trận tới 15 điểm.

Đạt M1 khi bên mạnh ghi ≥ 65% số điểm và khoảng tin cậy 95% (bootstrap theo trận) không chứa 50%.

    python scripts/measure_m1.py --matches 100 --workers 12
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from spike_ai.skill_sim import BOTS, GAME_ARGS, MATCH_RE, RUNNER  # noqa: E402

# Bản file của profile dựng sẵn trong SpikeMerged/Source/AI/BotProfile.h (cùng giá trị, cùng thứ tự trường).
PROFILE_FILES = {
    "easy_weak": dict(actThreshold=0.30, temperature=3.0, decisionIntervalFrames=1, reactionDelayFrames=0,
                      landingErrorPx=0.0, modelDecidesJump=0, modelJumpThreshold=0.30, jumpAfterSetProbability=0.0,
                      weightBump=1.0, weightSet=1.0, weightSpike=1.0, missProb=0.50, spikeNetProb=0.35, noJump=1,
                      slowPhaseProb=0.40, slowFactor=0.50, spikeInsteadProb=0.25),
    "medium": dict(actThreshold=0.30, temperature=3.0, decisionIntervalFrames=1, reactionDelayFrames=2,
                   landingErrorPx=25.0, modelDecidesJump=0, modelJumpThreshold=0.30, jumpAfterSetProbability=0.20,
                   weightBump=1.5, weightSet=0.5, weightSpike=1.5, missProb=0.30, spikeNetProb=0.0, noJump=0,
                   slowPhaseProb=0.20, slowFactor=0.70, spikeInsteadProb=0.0),
}  # fmt: skip
PAIRS = [("hard", "medium"), ("medium", "easy"), ("hard", "easy")]


def write_profile(profile: str, folder: Path) -> Path:
    path = folder / f"{profile}.txt"
    lines = ["version=1", *(f"{k}={v}" for k, v in PROFILE_FILES[profile].items())]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def run_side(left: str, right: str, seed: int, matches: int, work: Path) -> list[tuple[int, int]]:
    """`matches` trận: bot `left` sân trái, bot `right` sân phải. Trả về [(điểm trái, điểm phải)]."""
    left_model, left_profile = BOTS[left]
    right_model, right_profile = BOTS[right]
    env = {k: v for k, v in os.environ.items() if not k.startswith("SPIKE_")}
    env["SPIKE_MODEL_FILE"] = str(right_model)
    if right_profile:
        env["SPIKE_BOT_PROFILE"] = right_profile
    out = work / f"{left}_vs_{right}_{seed}"
    cmd = [str(RUNNER), "--out", str(out), "--matches", str(matches), "--max-frames", "54000",
           "--seed", str(seed), "--tag", f"m1_{left}_{right}", "--left-model", str(left_model), *GAME_ARGS]  # fmt: skip
    if left_profile:
        cmd += ["--left-profile-file", str(write_profile(left_profile, work))]
    done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True, env=env)
    shutil.rmtree(out, ignore_errors=True)  # chỉ cần tỉ số, bỏ log trận
    scores = [(int(m.group(1)), int(m.group(2))) for m in map(MATCH_RE.match, done.stdout.splitlines()) if m]
    if len(scores) != matches:
        raise RuntimeError(f"{left} vs {right} seed {seed}: đọc được {len(scores)}/{matches} trận\n{done.stdout}")
    return scores


def point_share(strong: np.ndarray, weak: np.ndarray, rng: np.random.Generator, boot: int = 5000) -> dict:
    """% điểm của bên mạnh + khoảng tin cậy 95% bootstrap (lấy mẫu lại theo trận)."""
    share = strong.sum() / (strong.sum() + weak.sum())
    idx = rng.integers(0, len(strong), size=(boot, len(strong)))
    s, w = strong[idx].sum(axis=1), weak[idx].sum(axis=1)
    lo, hi = np.percentile(s / (s + w), [2.5, 97.5])
    return {"share": float(share), "ci95": [float(lo), float(hi)], "wins": int((strong > weak).sum()),
            "matches": int(len(strong))}  # fmt: skip


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--matches", type=int, default=100, help="số trận MỖI chiều sân của mỗi cặp")
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--seed", type=int, default=9_100_000)
    ap.add_argument("--json", type=Path, help="ghi kết quả ra file json")
    args = ap.parse_args()

    per = max(1, args.matches // args.workers)
    chunks = [(args.seed + i * 10_000, min(per, args.matches - i * per)) for i in range(args.workers)]
    chunks = [c for c in chunks if c[1] > 0]
    if sum(n for _, n in chunks) < args.matches:  # phần dư vào chunk cuối
        s, n = chunks[-1]
        chunks[-1] = (s, n + args.matches - sum(n for _, n in chunks))

    rng = np.random.default_rng(1215)
    work = Path(tempfile.mkdtemp(prefix="m1_"))
    jobs = [(a, b, strong_left) for a, b in PAIRS for strong_left in (True, False)]
    results: dict = {}
    try:
        with ThreadPoolExecutor(args.workers) as pool:
            futures = {
                (a, b, sl, seed): pool.submit(run_side, *((a, b) if sl else (b, a)), seed, n, work)
                for a, b, sl in jobs
                for seed, n in chunks
            }
            for a, b in PAIRS:
                sides = {}
                for sl in (True, False):
                    rows = [x for (pa, pb, s, _), f in futures.items() if (pa, pb, s) == (a, b, sl) for x in f.result()]
                    arr = np.array(rows)
                    strong, weak = (arr[:, 0], arr[:, 1]) if sl else (arr[:, 1], arr[:, 0])
                    sides["strong_left" if sl else "strong_right"] = (strong, weak)
                strong = np.concatenate([v[0] for v in sides.values()])
                weak = np.concatenate([v[1] for v in sides.values()])
                res = point_share(strong, weak, rng)
                res["by_side"] = {k: point_share(v[0], v[1], rng) for k, v in sides.items()}
                res["pass"] = res["share"] >= 0.65 and res["ci95"][0] > 0.5
                results[f"{a}>{b}"] = res
                side = res["by_side"]
                print(f"{a:>6} vs {b:<6}: {res['share']:.1%} điểm  CI95 [{res['ci95'][0]:.1%}, {res['ci95'][1]:.1%}]"
                      f"  thắng {res['wins']}/{res['matches']}  (mạnh trái {side['strong_left']['share']:.1%},"
                      f" mạnh phải {side['strong_right']['share']:.1%})  -> {'ĐẠT' if res['pass'] else 'CHƯA ĐẠT'}",
                      flush=True)  # fmt: skip
    finally:
        shutil.rmtree(work, ignore_errors=True)

    m1 = all(r["pass"] for k, r in results.items() if k in ("hard>medium", "medium>easy"))
    print(f"M1 (Hard>Medium và Medium>Easy): {'ĐẠT' if m1 else 'CHƯA ĐẠT'}")
    if args.json:
        args.json.write_text(json.dumps({"args": vars(args) | {"json": str(args.json)}, "m1": m1, **results},
                                        ensure_ascii=False, indent=2), encoding="utf-8")  # fmt: skip
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
