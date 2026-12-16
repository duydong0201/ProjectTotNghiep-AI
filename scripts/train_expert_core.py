"""Train bot EXPERT trên core mới: DAgger từ chuyên gia ghi điểm, đo bằng đối thủ sân trái là chuyên gia.

    python scripts/train_expert_core.py --config configs/expert_core_v1.yaml [--iterations N]

Mỗi vòng:
    1. Tự chơi `matches_per_iteration` trận: bot phải = model tốt nhất hiện tại, chuyên gia cầm `expert_prob`
       lượt của nó; sân trái nửa số trận là chuyên gia (`--left-expert 1`), nửa là bot luật.
    2. Train trên log tự chơi CỘNG DỒN của lần chạy này (chỉ lượt chuyên gia sân phải).
    3. Xuất .bin, đo: model (sân phải, cài đặt như game) vs chuyên gia (sân trái), % điểm model ghi được.
    4. Giữ nếu hơn model đang giữ trên bộ đo VÀ không kém trên bộ xác nhận.

Chỉ nạp model qua file .bin (SPIKE_MODEL_FILE): KHÔNG chép header, KHÔNG build lại repo game.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from spike_ai import export_cpp, selfplay  # noqa: E402
from spike_ai import train as train_module  # noqa: E402
from spike_ai.paths import MODELS_DIR  # noqa: E402

MATCH_RE = re.compile(r"^\s+\S+: .+? (\d+) - (\d+) bot ML")
WORKERS = 12


def runner_path(ex: dict) -> Path:
    return Path(ex["game_dir"]) / ex["runner"]


def run_runner(ex: dict, model: Path, out: Path, matches: int, seed: int, args: list[str], tag: str,
               expert_prob: float = 0.0) -> list[tuple[int, int]]:  # fmt: skip
    """Chạy MatchRunner song song WORKERS tiến trình; trả về [(điểm trái, điểm phải)] mỗi trận."""
    env = {k: v for k, v in os.environ.items() if not k.startswith("SPIKE_")}
    env["SPIKE_MODEL_FILE"] = str(model)
    out.mkdir(parents=True, exist_ok=True)

    def one(chunk: tuple[int, int]) -> list[tuple[int, int]]:
        s, n = chunk
        cmd = [str(runner_path(ex)), "--out", str(out), "--matches", str(n), "--max-frames", str(ex["max_frames"]),
               "--seed", str(s), "--tag", tag, "--expert-prob", str(expert_prob), *map(str, args)]  # fmt: skip
        done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True,
                              env=env)  # fmt: skip
        rows = [(int(m.group(1)), int(m.group(2))) for m in map(MATCH_RE.match, done.stdout.splitlines()) if m]
        if len(rows) != n:
            raise RuntimeError(f"{tag} seed {s}: đọc được {len(rows)}/{n} trận\n{done.stdout[-2000:]}")
        return rows

    chunks = selfplay.split_seeds(matches, seed, WORKERS)
    with ThreadPoolExecutor(len(chunks)) as pool:
        return [r for part in pool.map(one, chunks) for r in part]


def evaluate(ex: dict, model: Path, seed: int, work: Path) -> dict:
    """Model (sân phải, cài đặt như game) vs chuyên gia (sân trái). % điểm model + CI95 bootstrap theo trận."""
    out = work / f"eval_{seed}"
    rows = run_runner(ex, model, out, ex["eval_matches"], seed, [*ex["game_args"], "--left-expert", "1"], "eval")
    shutil.rmtree(out, ignore_errors=True)  # log đo chỉ để tính điểm, rất nặng
    arr = np.array(rows)
    left, right = arr[:, 0], arr[:, 1]
    idx = np.random.default_rng(seed).integers(0, len(arr), (5000, len(arr)))
    boot = right[idx].sum(1) / (left[idx].sum(1) + right[idx].sum(1))
    return {"pct": float(right.sum() / (left.sum() + right.sum())),
            "ci95": [float(x) for x in np.percentile(boot, [2.5, 97.5])],
            "wins": int((right > left).sum()), "matches": len(arr)}  # fmt: skip


def fmt(e: dict) -> str:
    return f"{e['pct']:.1%} [{e['ci95'][0]:.1%}, {e['ci95'][1]:.1%}], thắng {e['wins']}/{e['matches']}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/expert_core_v1.yaml")
    ap.add_argument("--iterations", type=int)
    args = ap.parse_args()

    cfg = train_module.load_config(args.config)
    ex = cfg["expert"]
    n_iter = args.iterations or int(ex["iterations"])
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    run_dir = MODELS_DIR / f"{cfg['run_name']}_{stamp}"
    best_dir = run_dir / "best"
    best_dir.mkdir(parents=True)
    logs_root = Path(ex["logs"]) / stamp
    started = time.monotonic()

    best_file = best_dir / "start.bin"
    shutil.copyfile(ex["start_model"], best_file)
    print(f"== Model xuất phát: {ex['start_model']}", flush=True)
    best = evaluate(ex, best_file, ex["eval_seed"], run_dir)
    best_c = evaluate(ex, best_file, ex["confirm_seed"], run_dir)
    print(f"   vs chuyên gia: {fmt(best)} | xác nhận {fmt(best_c)}", flush=True)
    history = [{"iteration": 0, "model": ex["start_model"], "eval": best, "confirm": best_c, "kept": True}]
    data_dirs: list[str] = []
    # Seed MatchRunner là uint32: ddHHMM * 10000 ≤ 3.123.590.000 < 2^32.
    # Mỗi vòng 1000 seed; nửa sau (+500) cho các trận sân trái là bot luật.
    seed_base = int(datetime.now().strftime("%d%H%M")) * 10000
    assert seed_base + n_iter * 1000 + 500 + ex["matches_per_iteration"] < 2**32

    for it in range(1, n_iter + 1):
        t0 = time.monotonic()
        print(f"\n== Vòng {it}/{n_iter}", flush=True)
        half = ex["matches_per_iteration"] // 2
        for kind, extra in (("expert", ["--left-expert", "1"]), ("rule", [])):
            folder = logs_root / f"iter{it:02d}_{kind}"
            rows = run_runner(ex, best_file, folder, half, seed_base + it * 1000 + (0 if kind == "expert" else 500),
                              [*ex["play_args"], *extra], f"it{it:02d}{kind}", ex["expert_prob"])  # fmt: skip
            selfplay.compress_logs(folder)
            n_files = len(list(folder.glob("*.csv.gz")))
            if n_files != half:  # mỗi trận một file; thiếu = trùng seed/tên file ghi đè nhau
                raise RuntimeError(f"{folder}: {n_files} file log cho {half} trận")
            data_dirs.append(str(folder))
            pl, pr = sum(a for a, _ in rows), sum(b for _, b in rows)
            print(f"   tự chơi trái={kind}: {pl} - {pr} (bot phải {pr / (pl + pr):.1%})", flush=True)

        train_cfg = {k: v for k, v in cfg.items() if k != "expert"}
        train_cfg["data_dirs"] = list(data_dirs)
        train_cfg["run_name"] = f"{cfg['run_name']}_iter{it:02d}"
        cfg_path = run_dir / f"train_iter{it:02d}.yaml"
        cfg_path.write_text(yaml.safe_dump(train_cfg, allow_unicode=True, sort_keys=False), encoding="utf-8")
        model = selfplay.train_candidate(cfg_path, train_cfg["run_name"])
        header = export_cpp.export(model, run_dir / f"iter{it:02d}")
        cand_file = header.with_suffix(".bin")

        cand = evaluate(ex, cand_file, ex["eval_seed"], run_dir)
        kept = cand["pct"] > best["pct"]
        cand_c = None
        if kept:
            cand_c = evaluate(ex, cand_file, ex["confirm_seed"], run_dir)
            kept = cand_c["pct"] >= best_c["pct"]
        print(f"   model mới vs chuyên gia: {fmt(cand)}" + (f" | xác nhận {fmt(cand_c)}" if cand_c else ""))
        print(f"   đang giữ: {fmt(best)} | xác nhận {fmt(best_c)} -> {'GIỮ' if kept else 'BỎ'}"
              f"  ({(time.monotonic() - t0) / 60:.1f} phút)", flush=True)  # fmt: skip
        if kept:
            best, best_c = cand, cand_c
            best_file = best_dir / cand_file.name
            shutil.copyfile(cand_file, best_file)
            shutil.copyfile(header, best_dir / header.name)
            (best_dir / "model.txt").write_text(str(model), encoding="utf-8")
        history.append({"iteration": it, "model": str(model), "eval": cand, "confirm": cand_c, "kept": kept})
        (run_dir / "history.json").write_text(json.dumps(history, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"\nXong sau {(time.monotonic() - started) / 60:.1f} phút. Model tốt nhất: {best_file}")
    print(f"vs chuyên gia: {fmt(best)} | xác nhận {fmt(best_c)}. Lịch sử: {run_dir / 'history.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
