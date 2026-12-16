"""Người chơi giả lập cho model đánh giá người chơi (plan 2026-12-13, bước 2).

Một "người chơi giả lập" = nhân vật sân TRÁI (đúng chỗ người chơi thật đứng) do MatchRunner điều khiển với:
- đầu óc: chuyên gia ghi điểm (`--left-expert 1`) hoặc bot luật (`--left-expert 0`);
- profile kỹ năng (`--left-profile-file`): phản xạ chậm, đón lệch điểm rơi, đỡ hụt, đập hỏng, không nhảy, lúc chạy chậm.

Đối thủ sân phải là đúng 3 bot của game (model .bin + profile), chạy với cùng cài đặt như MyGame
(`--ml-quick-spike 0.5`, mặc định của game).
"""

from __future__ import annotations

import os
import re
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

GAME = Path("F:/DoAnTotNghiep/SpikeMerged")
RUNNER = GAME / "build/runner/RelWithDebInfo/MatchRunner.exe"
MODELS = Path("F:/DoAnTotNghiep/ProjectTotNghiep-AI/models")

# Ba mức bot của game: (file model, profile id hoặc None = không profile).
BOTS = {
    "easy": (MODELS / "easy_bc_v1_20261214-011443/spike_ai_action_random_forest.bin", "easy_weak"),
    "medium": (MODELS / "medium_bc_v1_w10_20261214-012238/spike_ai_action_random_forest.bin", "medium"),
    "hard": (MODELS / "selfplay_core_v2_20261211-020031/iter01/spike_ai_action_random_forest.bin", None),
}
LEVELS = ["easy", "medium", "hard"]
GAME_ARGS = ["--ml-quick-spike", "0.5"]  # MyGame: GAME_ML_QUICK_SPIKE = 0.5

MATCH_RE = re.compile(r"^\s+\S+: .+? (\d+) - (\d+) bot ML")


@dataclass
class SimPlayer:
    """Tham số kỹ năng của một người chơi giả lập (rút theo seed)."""

    pid: int
    expert: int  # 1 = chuyên gia làm đầu óc, 0 = bot luật
    reaction: int  # frame trễ phản xạ
    landing_err: float  # px lệch điểm đón
    miss: float  # xác suất đỡ hụt mỗi lần chạm
    spike_fail: float  # xác suất cú đập hỏng
    no_jump: int
    slow_prob: float  # xác suất rơi vào pha chạy chậm (mỗi ~1 s)
    slow_factor: float

    def profile_text(self) -> str:
        return "\n".join(
            [
                "version=1",
                "actThreshold=0.30",
                "temperature=3.0",
                "decisionIntervalFrames=1",
                f"reactionDelayFrames={self.reaction}",
                f"landingErrorPx={self.landing_err:.1f}",
                "modelDecidesJump=0",
                "modelJumpThreshold=0.3",
                "jumpAfterSetProbability=0.0",
                "weightBump=1",
                "weightSet=1",
                "weightSpike=1",
                f"missProb={self.miss:.3f}",
                f"spikeNetProb={self.spike_fail:.3f}",
                f"noJump={self.no_jump}",
                f"slowPhaseProb={self.slow_prob:.3f}",
                f"slowFactor={self.slow_factor:.3f}",
                "",
            ]
        )

    def as_dict(self) -> dict:
        return asdict(self)


def sample_player(pid: int, rng: np.random.Generator) -> SimPlayer:
    """Rút một người chơi: trình độ chung `t` ∈ [0,1] (0 = mới tập, 1 = rất giỏi) kéo mọi tham số cùng chiều,
    cộng nhiễu riêng từng tham số - để người chơi khác nhau cả về MỨC lẫn KIỂU yếu (hụt nhiều / chạy chậm...)."""
    # u^0.35: dồn nhiều người về phía giỏi - chỉ người gần như không lỗi mới tới mức Hard (đo thử 48 người
    # với t đều: nhãn Easy 33 / Medium 11 / Hard 4), cần nhiều người giỏi hơn để ba mức cân bằng.
    t = rng.uniform(0.0, 1.0) ** 0.35

    def knob(lo: float, hi: float, spread: float = 0.25) -> float:
        # lo ở người giỏi nhất, hi ở người yếu nhất, nhiễu ±spread của dải
        base = hi + (lo - hi) * t
        return float(np.clip(base + rng.normal(0.0, spread * abs(hi - lo) / 2), min(lo, hi), max(lo, hi)))

    return SimPlayer(
        pid=pid,
        expert=int(rng.uniform() < 0.15 + 0.85 * t),
        reaction=int(round(knob(0, 20))),
        landing_err=knob(0, 120),
        miss=knob(0.0, 0.45),
        spike_fail=knob(0.0, 0.6),
        no_jump=int(rng.uniform() > 0.2 + 0.8 * t),
        slow_prob=knob(0.0, 0.6),
        slow_factor=knob(1.0, 0.45),
    )


def run(
    player_file: Path | None, expert: int, level: str, seed: int, matches: int, out_dir: Path
) -> list[tuple[int, int]]:
    """Chạy `matches` trận người chơi giả lập (trái) vs bot `level` (phải). Trả về [(điểm trái, điểm phải)]."""
    model, profile = BOTS[level]
    env = dict(os.environ)
    for k in ("SPIKE_MODEL_FILE", "SPIKE_BOT_PROFILE", "SPIKE_BOT_PROFILE_FILE", "SPIKE_ML_QUICK_SPIKE"):
        env.pop(k, None)
    env["SPIKE_MODEL_FILE"] = str(model)
    if profile:
        env["SPIKE_BOT_PROFILE"] = profile
    cmd = [str(RUNNER), "--out", str(out_dir), "--matches", str(matches), "--max-frames", "54000",
           "--seed", str(seed), "--tag", level, "--left-expert", str(expert), *GAME_ARGS]  # fmt: skip
    if player_file is not None:
        cmd += ["--left-profile-file", str(player_file)]
    done = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", check=True, env=env)
    return [(int(m.group(1)), int(m.group(2))) for m in map(MATCH_RE.match, done.stdout.splitlines()) if m]
