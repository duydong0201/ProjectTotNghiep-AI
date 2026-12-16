import csv
import datetime as dt
import json

import pytest

from spike_ai.firestore_matches import (
    FINAL_INTENTS,
    MatchError,
    convert_documents,
    group_documents,
    load_raw_dir,
    merge_parts,
    split_doc_id,
    to_plain,
    to_replay,
)

START = {
    "Player": {"atk": 215, "def": 141, "speed": 200, "jump": 214},
    "Bot": {"atk": 120, "def": 132, "speed": 136, "jump": 142},
}


def act(frame, player=("None", "None"), bot=("None", "None")):
    return {
        "Frame": frame,
        "Player": {"Action": player[0], "Move": player[1]},
        "Bot": {"Action": bot[0], "Move": bot[1]},
    }


def doc(actions, **extra):
    base = {
        "user_id": "u1",
        "mode": "PvE",
        "part_index": 1,
        "has_more_parts": False,
        "event_frame_count": len(actions),
        "Start": START,
        "End": {"Player": {"score": 5}, "Bot": {"score": 1}},
        "end_reason": "completed",
        "Actions": actions,
    }
    base.update(extra)
    return base


def test_final_intents_match_cpp_enum_order():
    assert FINAL_INTENTS[0] == "None"
    assert FINAL_INTENTS.index("SpikeStrong") == 11
    assert FINAL_INTENTS.index("PrepareAttackServe") == 12
    assert FINAL_INTENTS.index("LaunchAttackServe") == 13
    assert len(FINAL_INTENTS) == 14


def test_split_doc_id_and_grouping():
    assert split_doc_id("u1_20261412_150232247_p2") == ("u1_20261412_150232247", 2)
    assert split_doc_id("u1_20261412_150232247") == ("u1_20261412_150232247", None)
    groups = group_documents({"m_p2": {}, "m": {}, "other": {}})
    assert [doc_id for doc_id, _ in groups["m"]] == ["m", "m_p2"]
    assert list(groups) == ["m", "other"]


def test_single_document_to_replay():
    match = merge_parts("m", [("m", doc([act(141, ("Serve", "None")), act(140, bot=("None", "Right")), act(142)]))])
    assert match.complete and match.parts == 1 and match.problems == []
    assert [f["Frame"] for f in match.frames] == [140, 141, 142]

    replay = to_replay(match)
    assert replay["version"] == 1 and replay["match_id"] == "m" and replay["player_id"] == "u1"
    assert replay["opponent_id"] == "BOT"
    assert replay["stats"] == {"player": [215, 141, 200, 214], "bot": [120, 132, 136, 142]}
    assert replay["recorded_score"] == [5, 1]
    assert "seed" not in replay
    # Phía không có thao tác bị bỏ, frame trống bị bỏ (ReplayFile hiểu thiếu là None/None).
    assert replay["frames"] == [
        {"Frame": 140, "Bot": {"Action": "None", "Move": "Right"}},
        {"Frame": 141, "Player": {"Action": "Serve", "Move": "None"}},
    ]


def test_parts_are_merged_in_order():
    part1 = doc([act(10, ("Jump", "None")), act(11)], has_more_parts=True, End=None)
    part2 = doc([act(12, ("None", "Left"))], part_index=2, End={"Player": {"score": 7}, "Bot": {"score": 3}})
    match = merge_parts("m", [("m_p2", part2), ("m", part1)])
    assert match.parts == 2 and match.complete and match.problems == []
    assert [f["Frame"] for f in match.frames] == [10, 11, 12]
    assert to_replay(match)["recorded_score"] == [7, 3]


def test_missing_part_marks_match_incomplete():
    match = merge_parts("m", [("m", doc([act(10)], has_more_parts=True))])
    assert not match.complete
    assert any("has_more_parts" in p for p in match.problems)

    only_second = merge_parts("m", [("m_p2", doc([act(10)], part_index=2))])
    assert not only_second.complete
    assert any("thiếu phần" in p for p in only_second.problems)


def test_frame_repeated_across_parts_is_an_error():
    part1 = doc([act(10)], has_more_parts=True)
    part2 = doc([act(10)], part_index=2)
    with pytest.raises(MatchError, match="Frame 10 trùng"):
        merge_parts("m", [("m", part1), ("m_p2", part2)])


@pytest.mark.parametrize(
    ("bad", "message"),
    [
        (act(5, ("Smash", "None")), "Smash"),
        (act(5, ("None", "Up")), "None/Left/Right"),
        ({"Frame": "5", "Player": None, "Bot": None}, "Frame kiểu số nguyên"),
        ({"Frame": -1}, "ngoài khoảng"),
        ({"Frame": 5, "Player": "Jump"}, "phải là object"),
    ],
)
def test_bad_action_is_rejected_with_location(bad, message):
    with pytest.raises(MatchError, match=message):
        merge_parts("m", [("m", doc([act(4), bad]))])


def test_null_action_and_move_mean_none():
    match = merge_parts("m", [("m", doc([{"Frame": 3, "Player": {"Action": None, "Move": None}, "Bot": None}]))])
    assert match.frames == [act(3)]


def test_event_frame_count_mismatch_is_reported():
    match = merge_parts("m", [("m", doc([act(1)], event_frame_count=3))])
    assert any("event_frame_count=3" in p for p in match.problems)


def test_packets_format_is_supported():
    old = {
        "user_id": "u1",
        "mode": "PvE",
        "status": "ended",
        "total_event_frames": 2,
        "StartData": START,
        "EndData": {"Player": {"score": 0}, "Bot": {"score": 0}},
        "packets": [
            {"id": "000002_Action", "TypeMsg": "Action", "Data": [act(21, bot=("Bump", "None"))]},
            {"id": "000000_Start", "TypeMsg": "Start", "Data": START},
            {"id": "000001_Action", "TypeMsg": "Action", "Data": [act(20, ("Serve", "None"))]},
            {"id": "000003_End", "TypeMsg": "End", "Data": {"Player": {"score": 0}, "Bot": {"score": 0}}},
        ],
    }
    match = merge_parts("old", [("old", old)])
    assert match.complete and match.problems == []
    assert [f["Frame"] for f in match.frames] == [20, 21]
    assert to_replay(match)["stats"]["bot"] == [120, 132, 136, 142]


def test_missing_or_invalid_stats_are_left_out():
    match = merge_parts("m", [("m", doc([act(1, ("Jump", "None"))], Start={"Player": {"atk": 0}}))])
    assert "stats" not in to_replay(match)


def test_to_plain_converts_timestamps():
    when = dt.datetime(2026, 12, 14, 8, 50, 7, tzinfo=dt.timezone(dt.timedelta(hours=7)))
    assert to_plain({"a": [when, (1, 2)]}) == {"a": ["2026-12-14T01:50:07Z", [1, 2]]}


def test_convert_documents_writes_replays_and_index(tmp_path):
    docs = {
        "m": doc([act(10, ("Jump", "None"))], has_more_parts=True),
        "m_p2": doc([act(11, ("None", "Left"))], part_index=2),
        "pvp": doc([act(1, ("Serve", "None"))], mode="PvP"),
        "broken": doc([act(1, ("Smash", "None"))]),
    }
    result = convert_documents(docs, tmp_path, ["PvE"])

    assert [p.name for p in result.written] == ["m.json"]
    assert "broken" in result.skipped
    replay = json.loads((tmp_path / "replay" / "m.json").read_text(encoding="utf-8"))
    assert [f["Frame"] for f in replay["frames"]] == [10, 11]

    with (tmp_path / "index.csv").open(encoding="utf-8") as f:
        rows = {r["match_id"]: r for r in csv.DictReader(f)}
    assert set(rows) == {"m", "broken"}
    assert rows["m"]["parts"] == "2" and rows["m"]["complete"] == "True"
    assert rows["broken"]["problems"].startswith("BỎ QUA")


def test_offline_round_trip_through_raw_dir(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "m.json").write_text(json.dumps(doc([act(1, ("Jump", "None"))])), encoding="utf-8")
    docs = load_raw_dir(raw)
    assert list(docs) == ["m"]
    assert len(convert_documents(docs, tmp_path).written) == 1


def test_config_and_move_x_are_carried_into_replay():
    first = doc(
        [act(10, ("Jump", "None"))],
        has_more_parts=True,
        seed=4242,
        keep_slowmo=False,
        spike_assist=False,
        game_version="core-abc",
    )
    second = doc([{"Frame": 11, "Player": {"Action": "None", "Move": "Left", "MoveX": -7.5}}], part_index=2)
    match = merge_parts("m", [("m", first), ("m_p2", second)])
    assert match.problems == []
    replay = to_replay(match)
    assert replay["seed"] == 4242 and replay["keep_slowmo"] is False and replay["game_version"] == "core-abc"
    assert replay["frames"][1] == {"Frame": 11, "Player": {"Action": "None", "Move": "Left", "MoveX": -7.5}}


def test_move_x_alone_keeps_the_frame():
    match = merge_parts("m", [("m", doc([{"Frame": 2, "Player": {"Action": "None", "Move": "None", "MoveX": 3.0}}]))])
    assert to_replay(match)["frames"] == [{"Frame": 2, "Player": {"Action": "None", "Move": "None", "MoveX": 3.0}}]


@pytest.mark.parametrize(
    ("extra", "message"),
    [({"seed": -1}, "seed -1"), ({"seed": "42"}, "seed '42'"), ({"keep_slowmo": 1}, "keep_slowmo 1")],
)
def test_bad_config_is_dropped_and_reported(extra, message):
    match = merge_parts("m", [("m", doc([act(1)], **extra))])
    assert next(iter(extra)) not in to_replay(match)
    assert any(message in p for p in match.problems)


def test_bad_move_x_is_rejected():
    with pytest.raises(MatchError, match="MoveX"):
        merge_parts("m", [("m", doc([{"Frame": 1, "Player": {"Action": "None", "Move": "Left", "MoveX": "fast"}}]))])
