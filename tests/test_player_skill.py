"""Test player_skill.py: chỉ số kỹ năng người chơi đếm đúng trên trận dựng tay, và cách gán nhãn mức."""

import numpy as np
import pandas as pd
import pytest

from spike_ai.player_skill import FEATURES, label_from_points, skill_features
from spike_ai.schema import load_spec, raw_column_names

AS = load_spec("v1")["enums"]["ActionState"]
FI = load_spec("v1")["enums"]["FinalIntent"]
PLAYER, OPP, NONE = 0, 3, 8


def _match(n=100):
    cols = raw_column_names(load_spec("v1")) + ["rally_last_touch_kind"]
    df = pd.DataFrame({c: np.zeros(n) for c in cols})
    df["p_x"], df["p_y"] = 500.0, 265.0
    df["o_x"], df["o_y"] = 2000.0, 265.0
    df["ball_x"], df["ball_y"] = 1370.0, 1200.0
    df["ball_state_frame"] = -1
    df["rally_last_touch"] = NONE
    df["p_input_move"] = 7.0
    return df


def _touch(df, row, entity, kind):
    df.loc[row:, "rally_last_touch"] = entity
    df.loc[row:, "rally_touch_count"] = df.loc[row - 1, "rally_touch_count"] + 1
    df.loc[row:, "rally_last_touch_kind"] = AS[kind]


def test_every_feature_present_and_points_pct():
    df = _match()
    df.loc[30:, "score_left"] = 1
    df.loc[60:, "score_right"] = 1
    df.loc[90:, "score_right"] = 2
    f = skill_features(df)
    assert list(f) == FEATURES
    assert f["pct_points"] == pytest.approx(1 / 3)


def test_spike_kill_and_spike_error_and_self_error_share():
    df = _match()
    _touch(df, 5, OPP, "SpikeMedium")  # đối thủ đánh sang
    _touch(df, 10, PLAYER, "Set")
    _touch(df, 15, PLAYER, "SpikeStrong")  # đập ghi điểm
    df.loc[20:, "score_left"] = 1
    _touch(df, 25, OPP, "SpikeMedium")
    _touch(df, 30, PLAYER, "SpikeLight")  # đập hỏng: mất điểm ngay, mình chạm cuối
    df.loc[35:, "score_right"] = 1
    f = skill_features(df)
    assert f["spike_kill_rate"] == pytest.approx(0.5)
    assert f["spike_err_rate"] == pytest.approx(0.5)
    assert f["self_err_share"] == pytest.approx(1.0)
    assert f["def_rate"] == pytest.approx(1.0)  # cả hai lần bóng sang đều chạm lại được
    assert f["quick_spike_rate"] == pytest.approx(0.5)  # lượt 2 đập ngay quả đầu


def test_ball_dropped_counts_as_defence_failure():
    df = _match()
    _touch(df, 5, OPP, "SpikeMedium")
    df.loc[20:, "score_right"] = 1  # bóng rơi sân mình, mình không chạm
    f = skill_features(df)
    assert f["def_rate"] == 0.0
    assert f["self_err_share"] == 0.0


@pytest.mark.parametrize(
    ("pcts", "label"),
    [
        ({"easy": 0.45, "medium": 0.20, "hard": 0.05}, "easy"),
        ({"easy": 0.80, "medium": 0.55, "hard": 0.30}, "medium"),
        ({"easy": 1.00, "medium": 0.95, "hard": 0.70}, "hard"),  # thắng đậm cả Hard -> Hard
        ({"easy": 0.05, "medium": 0.00, "hard": 0.00}, "easy"),  # thua đậm cả Easy -> Easy
    ],
)
def test_label_is_level_closest_to_even_match(pcts, label):
    assert label_from_points(pcts) == label
