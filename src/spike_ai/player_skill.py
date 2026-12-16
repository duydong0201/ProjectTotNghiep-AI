"""Chỉ số kỹ năng của người chơi (sân TRÁI, entity 0) từ log một trận xếp hạng - đầu vào model đánh giá.

Mọi chỉ số đều là TỈ LỆ hoặc TRUNG BÌNH (chuẩn hoá theo số rally / lượt / cú), để trận dài ngắn so được với nhau.
Chỉ dùng cột log schema v3 mà game có cửa sổ cũng ghi được, nên trích được cho người chơi thật.
"""

from __future__ import annotations

import math
from collections import Counter

import numpy as np
import pandas as pd

from .eval_ingame import ALIVE, SPIKE_STATES, touch_events

ME, OPP = 0, 3  # entity người chơi (trái) / bot (phải)
NET_X = 1370.0  # schema/feature_spec.v1.json constants.NET_X
SPIKE_KINDS = ("SpikeLight", "SpikeMedium", "SpikeStrong")

FEATURES = [
    "pct_points",  # % điểm thắng
    "avg_rally_s",  # độ dài rally trung bình (giây)
    "def_rate",  # bóng đối thủ đưa sang -> mình chạm lại được
    "zone_miss_rate",  # bóng vào tầm (đã chạy tới) mà không chạm
    "spikes_per_poss",  # số cú đập / lượt cầm bóng
    "spike_kill_rate",  # cú đập ghi điểm ngay
    "spike_err_rate",  # cú đập mất điểm ngay (lưới/ngoài)
    "spike_entropy",  # đa dạng J/K/L (0..1)
    "sjs_rate",  # lượt có Set -> Jump -> Spike
    "quick_spike_rate",  # lượt đập ngay quả đầu
    "bump_over_rate",  # lượt kết thúc bằng Bump/Set đưa bóng sang (không tấn công)
    "ace_rate",  # giao bóng ăn điểm
    "serve_err_rate",  # giao bóng hỏng
    "self_err_share",  # điểm mất do mình chạm cuối / điểm mất
    "react_frames",  # trung vị số frame từ lúc bóng qua lưới sang sân mình tới lúc bắt đầu chạy
    "landing_dist",  # khoảng cách trung bình tới bóng lúc bóng rơi xuống sân mình (mất điểm)
    "idle_frac",  # tỉ lệ frame bóng sống mà mình đứng yên không bấm gì
    "jump_frac",  # tỉ lệ frame bóng sống mình ở trên không
]


def _rate(a: float, b: float, empty: float = 0.0) -> float:
    return float(a) / b if b else empty


def skill_features(df: pd.DataFrame, dt_ms: float = 1000.0 / 60.0) -> dict:
    """Vector chỉ số kỹ năng của người chơi sân trái trong một trận."""
    alive = (df["ball_state_frame"] == ALIVE).to_numpy()
    sl = df["score_left"].to_numpy()
    sr = df["score_right"].to_numpy()
    won_at = np.flatnonzero(np.diff(sl) > 0) + 1
    lost_at = np.flatnonzero(np.diff(sr) > 0) + 1
    won, lost = len(won_at), len(lost_at)
    point_rows = np.sort(np.r_[won_at, lost_at])
    won_set, lost_set = set(won_at.tolist()), set(lost_at.tolist())

    ev = touch_events(df).to_dict("records")

    def point_after(row: int) -> int | None:
        k = np.searchsorted(point_rows, row, side="right")
        return int(point_rows[k]) if k < len(point_rows) else None

    def same_point(r1: int, r2: int) -> bool:
        return not np.any((point_rows > r1) & (point_rows <= r2))

    c = Counter()
    kinds = Counter()
    y = df["p_y"].to_numpy(float)
    for i, e in enumerate(ev):
        nxt = ev[i + 1] if i + 1 < len(ev) and same_point(e["row"], ev[i + 1]["row"]) else None
        end = point_after(e["row"])
        if e["entity"] == OPP and (nxt is None or nxt["entity"] != OPP):
            # bóng đối thủ đưa sang sân mình (kể cả giao bóng): mình có chạm lại không
            if nxt is not None and nxt["entity"] == ME:
                c["def_ok"] += 1
            elif end in lost_set:
                c["def_fail"] += 1
        if e["entity"] != ME:
            continue
        if e["kind"] == "Serve":
            c["serves"] += 1
            if nxt is None and end in won_set:
                c["aces"] += 1
            elif nxt is None and end in lost_set:
                c["serve_err"] += 1
            continue
        if e["kind"] in SPIKE_STATES:
            c["spikes"] += 1
            if e["kind"] in SPIKE_KINDS:
                kinds[e["kind"]] += 1
            if nxt is None and end in won_set:
                c["kills"] += 1
            elif nxt is None and end in lost_set:
                c["spike_err"] += 1
        prev = ev[i - 1] if i > 0 else None
        if prev is None or prev["entity"] != ME or prev["kind"] == "Serve" or not same_point(prev["row"], e["row"]):
            # đầu một lượt cầm bóng: gom chuỗi chạm liên tiếp của mình
            chain, j = [e], i
            while j + 1 < len(ev) and ev[j + 1]["entity"] == ME and same_point(ev[j]["row"], ev[j + 1]["row"]):
                j += 1
                chain.append(ev[j])
            c["poss"] += 1
            ks = [x["kind"] for x in chain]
            if ks[0] in SPIKE_STATES:
                c["quick"] += 1
            if any(k == "Set" for k in ks) and any(
                x["kind"] in SPIKE_STATES and y[x["row"]] > 265.0 for x in chain[1:]
            ):
                c["sjs"] += 1
            if ks[-1] not in SPIKE_STATES:
                c["bump_over"] += 1

    # điểm mất do mình chạm cuối (đập hỏng, đỡ ra ngoài...) / mọi điểm mất
    touch_rows = np.array([e["row"] for e in ev], dtype=int)
    touch_ent = np.array([e["entity"] for e in ev], dtype=int)
    for r in lost_at:
        k = np.searchsorted(touch_rows, r, side="left") - 1
        # cú chạm cuối phải thuộc ĐÚNG điểm này: không có điểm nào ghi giữa cú chạm và dòng r
        if k >= 0 and not np.any((point_rows > touch_rows[k]) & (point_rows < r)) and touch_ent[k] == ME:
            c["self_err"] += 1

    # phản xạ: bóng qua lưới sang sân trái (ball_x < NET_X) khi đang sống -> frame đầu tiên mình bấm di chuyển
    bx = df["ball_x"].to_numpy(float)
    move = df["p_input_move"].fillna(0).to_numpy()
    intent = df["p_input_intent"].fillna(0).to_numpy()
    cross = np.flatnonzero(alive[1:] & alive[:-1] & (bx[1:] < NET_X) & (bx[:-1] >= NET_X)) + 1
    reacts = []
    for r in cross:
        stop = point_after(r) or len(df)
        seg = np.flatnonzero(move[r:stop] != 0)
        if len(seg):
            reacts.append(int(seg[0]))
    # khoảng cách tới bóng lúc mất điểm mà bóng rơi bên sân mình
    px = df["p_x"].to_numpy(float)
    dists = [abs(px[r - 1] - bx[r - 1]) for r in lost_at if r > 0 and bx[r - 1] < NET_X]

    rally_frames = []
    edges = np.flatnonzero(np.diff(np.r_[0, alive.astype(int), 0]))
    for s, e in zip(edges[::2], edges[1::2], strict=True):
        rally_frames.append(e - s)

    n_alive = max(int(alive.sum()), 1)
    total_k = sum(kinds.values())
    entropy = -sum((v / total_k) * math.log(v / total_k) for v in kinds.values() if v) / math.log(3) if total_k else 0.0
    # bóng vào tầm (< 60% như Bump) mà không chạm
    from .policy import detect_percent

    pct = detect_percent(df["p_x"], df["p_y"], df["ball_x"], df["ball_y"], "player")
    in_zone = alive & (np.asarray(pct) < 60.0) & (bx < NET_X)
    zone_eps = zone_miss = 0
    ze = np.flatnonzero(np.diff(np.r_[0, in_zone.astype(int), 0]))
    my_touch = set(touch_rows[touch_ent == ME].tolist())
    for s, e in zip(ze[::2], ze[1::2], strict=True):
        zone_eps += 1
        if not any(r in my_touch for r in range(s, min(e + 2, len(df)))):
            zone_miss += 1

    return {
        "pct_points": _rate(won, won + lost, 0.5),
        "avg_rally_s": float(np.mean(rally_frames)) * dt_ms / 1000.0 if rally_frames else 0.0,
        "def_rate": _rate(c["def_ok"], c["def_ok"] + c["def_fail"]),
        "zone_miss_rate": _rate(zone_miss, zone_eps),
        "spikes_per_poss": _rate(c["spikes"], c["poss"]),
        "spike_kill_rate": _rate(c["kills"], c["spikes"]),
        "spike_err_rate": _rate(c["spike_err"], c["spikes"]),
        "spike_entropy": entropy,
        "sjs_rate": _rate(c["sjs"], c["poss"]),
        "quick_spike_rate": _rate(c["quick"], c["poss"]),
        "bump_over_rate": _rate(c["bump_over"], c["poss"]),
        "ace_rate": _rate(c["aces"], c["serves"]),
        "serve_err_rate": _rate(c["serve_err"], c["serves"]),
        "self_err_share": _rate(c["self_err"], lost),
        "react_frames": float(np.median(reacts)) if reacts else 60.0,
        "landing_dist": float(np.mean(dists)) if dists else 0.0,
        "idle_frac": float((alive & (move == 0) & (intent == 0)).sum()) / n_alive,
        "jump_frac": float((alive & (y > 265.0)).sum()) / n_alive,
    }


def label_from_points(pct_by_level: dict[str, float], levels=("easy", "medium", "hard")) -> str:
    """Nhãn mức phù hợp (plan mục 1): mức mà người chơi ghi được % điểm GẦN 50% nhất.

    Thua đậm cả mức thấp nhất -> mức thấp nhất; thắng đậm cả mức cao nhất -> mức cao nhất (cũng là "gần 50% nhất").
    """
    return min(levels, key=lambda lv: abs(pct_by_level[lv] - 0.5))
