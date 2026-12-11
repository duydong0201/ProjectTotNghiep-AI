"""Test vong tu hoc: giu model tot hon, tra lai model cu khi model moi kem hon; khong dong toi game chinh."""

import types
from pathlib import Path

import pytest
import yaml

from spike_ai import selfplay


def test_decide_needs_a_real_gain():
    assert selfplay.decide(40.0, 42.0, 0.0)
    assert not selfplay.decide(40.0, 40.0, 0.0)
    assert not selfplay.decide(40.0, 41.0, 2.0)


def test_train_config_drops_selfplay_section(tmp_path):
    cfg = {"run_name": "sp", "schema": "v1", "selfplay": {"game_dir": "x"}}
    path = selfplay.train_config(cfg, tmp_path, 3)
    written = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert "selfplay" not in written and written["run_name"] == "sp_iter03"


@pytest.fixture
def fake_game(tmp_path, monkeypatch):
    """Repo game gia: 2 header; MatchRunner, build, train, export deu gia lap."""
    game = tmp_path / "game"
    (game / "Source/AI/Generated").mkdir(parents=True)
    (game / "Source/AI/Generated" / selfplay.HEADER_NAME).write_text("model game chinh", encoding="utf-8")
    monkeypatch.setattr(selfplay, "MODELS_DIR", tmp_path / "models")
    monkeypatch.setattr(selfplay, "REPORTS_DIR", tmp_path)
    (tmp_path / "experiments.md").write_text("", encoding="utf-8")
    monkeypatch.setattr(selfplay, "build_runner", lambda sp: None)
    monkeypatch.setattr(selfplay, "run_matches", lambda sp, out, n, seed, tag, expert_prob=0.0: "TONG: gia")

    def fake_train(config_path, run_name):
        return Path(config_path).with_suffix(".joblib")

    def fake_export(model, out_dir):
        out = Path(out_dir) / selfplay.HEADER_NAME
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(f"model {Path(model).stem}", encoding="utf-8")
        return out

    monkeypatch.setattr(selfplay, "train_candidate", fake_train)
    monkeypatch.setattr(selfplay.export_cpp, "export", fake_export)
    cfg = {
        "run_name": "sp",
        "schema": "v1",
        "selfplay": {
            "game_dir": str(game),
            "vcvars": "x",
            "auto_logs": str(tmp_path / "auto"),
            "matches_per_iteration": 2,
        },
    }
    path = tmp_path / "sp.yaml"
    path.write_text(yaml.safe_dump(cfg), encoding="utf-8")
    return game, path


def _scores(monkeypatch, values):
    it = iter(values)
    monkeypatch.setattr(selfplay, "score_ml", lambda sp, d: {"pct_diem_thang": next(it)})


def test_better_model_is_kept_worse_model_is_rolled_back(fake_game, monkeypatch):
    game, cfg = fake_game
    _scores(monkeypatch, [40.0, 45.0, 43.0])  # xuat phat, vong 1 tot hon, vong 2 kem hon
    out = selfplay.run(str(cfg), iterations=2)

    kept = [h["kept"] for h in out["history"]]
    assert kept == [True, True, False]
    auto = (game / "Source/AI/GeneratedAuto" / selfplay.HEADER_NAME).read_text(encoding="utf-8")
    assert auto == "model train_iter01"  # vong 2 bi bo -> tra lai model vong 1
    best = Path(out["run_dir"]) / "best" / selfplay.HEADER_NAME
    assert best.read_text(encoding="utf-8") == "model train_iter01"


def test_main_game_model_is_never_touched(fake_game, monkeypatch):
    game, cfg = fake_game
    _scores(monkeypatch, [40.0, 50.0])
    selfplay.run(str(cfg), iterations=1)
    assert (game / "Source/AI/Generated" / selfplay.HEADER_NAME).read_text(encoding="utf-8") == "model game chinh"


def test_compressed_logs_are_read_like_plain_csv(tmp_path):
    """Log tự sinh được nén .csv.gz: bộ đọc dữ liệu và eval_ingame phải đọc như .csv thường."""
    import numpy as np
    import pandas as pd

    from spike_ai.data import load_dirs
    from spike_ai.schema import load_spec, raw_column_names

    folder = tmp_path / "auto" / "iter_01"
    folder.mkdir(parents=True)
    df = pd.DataFrame({c: np.zeros(5) for c in raw_column_names(load_spec("v1"))})
    df["schema_version"], df["match_id"] = 1, "auto_s1_m000_BOTRULE"
    df.to_csv(folder / "auto_s1_m000_BOTRULE.csv", index=False)
    (folder / "x_feat.csv").write_text("a\n1\n", encoding="utf-8")

    selfplay.compress_logs(folder)

    assert sorted(p.name for p in folder.iterdir()) == ["auto_s1_m000_BOTRULE.csv.gz", "x_feat.csv.gz"]
    loaded = load_dirs([tmp_path / "auto"], expected_version="v1")
    assert len(loaded) == 5 and set(loaded["match_id"]) == {"auto_s1_m000_BOTRULE"}


def test_eval_logs_are_deleted_after_scoring(tmp_path, monkeypatch):
    eval_dir = tmp_path / "eval" / "iter01"

    def fake_run(sp, out, n, seed, tag, expert_prob=0.0):
        out.mkdir(parents=True)
        (out / "m.csv").write_text("x", encoding="utf-8")
        return "TONG"

    fake_side = {
        "pct_diem_thang": 50.0,
        "diem_thang": 1,
        "diem_mat": 1,
        "cu_dap_trung_moi_tran": 1.0,
        "set_moi_tran": 0.0,
        "jump_moi_tran": 0.0,
        "chuoi_set_jump_spike": 0,
    }
    monkeypatch.setattr(selfplay, "run_matches", fake_run)
    monkeypatch.setattr(selfplay.eval_ingame, "evaluate", lambda paths: {"sides": {"phải": fake_side}})
    assert selfplay.score_ml({}, eval_dir)["pct_diem_thang"] == 50.0
    assert not eval_dir.exists()


def test_train_config_uses_only_the_last_selfplay_iterations(tmp_path):
    auto = tmp_path / "auto"
    for name in ("iter_A_01", "iter_A_02", "iter_B_01"):
        (auto / name).mkdir(parents=True)
    cfg = {
        "run_name": "sp",
        "data_dirs": [str(tmp_path / "v1"), str(auto)],
        "selfplay": {"auto_logs": str(auto), "keep_last_iterations": 2},
    }
    written = yaml.safe_load(selfplay.train_config(cfg, tmp_path, 1).read_text(encoding="utf-8"))
    assert [Path(d).name for d in written["data_dirs"]] == ["v1", "iter_A_02", "iter_B_01"]


def test_stops_after_consecutive_rejections(fake_game, monkeypatch):
    game, cfg = fake_game
    data = yaml.safe_load(cfg.read_text(encoding="utf-8"))
    data["selfplay"]["stop_after_rejections"] = 2
    cfg.write_text(yaml.safe_dump(data), encoding="utf-8")
    _scores(monkeypatch, [40.0, 39.0, 38.0, 99.0])  # 2 vong bi bo -> dung, khong chay vong 3
    out = selfplay.run(str(cfg), iterations=5)
    assert [h["iteration"] for h in out["history"]] == [0, 1, 2]


def test_expert_plays_only_in_selfplay_never_in_evaluation(fake_game, monkeypatch):
    """Chuyên gia chỉ điều khiển lúc TỰ CHƠI (sinh nhãn); lúc ĐO phải là bot ML thuần."""
    game, cfg = fake_game
    data = yaml.safe_load(cfg.read_text(encoding="utf-8"))
    data["selfplay"]["expert_prob"] = 0.5
    cfg.write_text(yaml.safe_dump(data), encoding="utf-8")
    calls = []
    monkeypatch.setattr(
        selfplay,
        "run_matches",
        lambda sp, out, n, seed, tag, expert_prob=0.0: calls.append((tag, expert_prob)) or "TONG",
    )

    def fake_score(sp, d):
        selfplay.run_matches(sp, d, 1, 1, "eval")  # như score_ml thật: đo không truyền expert_prob
        return {"pct_diem_thang": 40.0}

    monkeypatch.setattr(selfplay, "score_ml", fake_score)
    selfplay.run(str(cfg), iterations=1)
    assert ("it01", 0.5) in calls
    assert all(p == 0.0 for tag, p in calls if tag == "eval")


def test_runner_args_are_passed_to_every_call(tmp_path, monkeypatch):
    seen = []

    class Done:
        stdout = "TONG: bot luat 1 - 2 bot ML\n"

    monkeypatch.setattr(selfplay.subprocess, "run", lambda cmd, **kw: seen.append(cmd) or Done())
    sp = {"game_dir": str(tmp_path), "runner_args": ["--jump-after-set", "1.0"]}
    assert selfplay.run_matches(sp, tmp_path / "out", 2, 7, "t").startswith("TONG")
    assert seen[0][-2:] == ["--jump-after-set", "1.0"]


def test_confirm_set_can_veto_a_lucky_model(fake_game, monkeypatch):
    """Model mới thắng trên bộ đo chính nhưng thua trên bộ xác nhận -> không giữ."""
    game, cfg = fake_game
    data = yaml.safe_load(cfg.read_text(encoding="utf-8"))
    data["selfplay"]["confirm_seed"] = 300000
    cfg.write_text(yaml.safe_dump(data), encoding="utf-8")
    # thứ tự gọi: xuất phát (chính, xác nhận), vòng 1 (chính, xác nhận), vòng 2 (chính, xác nhận)
    _scores(monkeypatch, [40.0, 40.0, 45.0, 38.0, 46.0, 41.0])
    out = selfplay.run(str(cfg), iterations=2)
    assert [h["kept"] for h in out["history"]] == [True, False, True]


def test_recent_selfplay_dirs_ignores_the_live_viewing_folder(tmp_path):
    """Lỗi 21/10: 'xem_truc_tiep' xếp sau 'iter_*' theo tên nên bị lấy làm vòng mới nhất,
    kéo log trận đang xem (ghi dở, có NaN) vào train."""
    for name in ("iter_A_01", "iter_A_02", "xem_truc_tiep"):
        (tmp_path / name).mkdir()
    assert [p.name for p in selfplay.recent_selfplay_dirs(tmp_path, 2)] == ["iter_A_01", "iter_A_02"]


def test_max_minutes_stops_before_starting_a_new_iteration(fake_game, monkeypatch):
    game, cfg = fake_game
    _scores(monkeypatch, [40.0, 50.0, 60.0])
    clock = iter([0.0, 0.0, 10 * 60.0, 10 * 60.0])  # bat dau, truoc vong 1, truoc vong 2 (da qua 10 phut)
    monkeypatch.setattr(selfplay.time, "monotonic", lambda: next(clock))
    out = selfplay.run(str(cfg), iterations=5, max_minutes=5)
    assert [h["iteration"] for h in out["history"]] == [0, 1]


def test_opponent_is_rule_bot_by_default():
    assert selfplay.opponent_models({}) == (None, None)
    assert selfplay.with_opponent({"a": 1}, None) == {"a": 1}


def test_model_opponent_uses_fixed_eval_model(tmp_path):
    play, fixed = tmp_path / "play.bin", tmp_path / "fixed.bin"
    play.write_bytes(b"x")
    fixed.write_bytes(b"x")
    sp = {"opponent": "model", "opponent_model": str(play), "eval_opponent_model": str(fixed)}
    assert selfplay.opponent_models(sp) == (play, fixed)
    # khong ghi eval_opponent_model -> do bang chinh doi thu tu choi
    assert selfplay.opponent_models({"opponent": "model", "opponent_model": str(play)}) == (play, play)


def test_model_opponent_must_exist(tmp_path):
    with pytest.raises(FileNotFoundError):
        selfplay.opponent_models({"opponent": "model", "opponent_model": str(tmp_path / "khong_co.bin")})
    with pytest.raises(ValueError):
        selfplay.opponent_models({"opponent": "nguoi"})


def test_run_matches_passes_left_model(tmp_path, monkeypatch):
    seen = {}

    def fake_run(cmd, **kwargs):
        seen["cmd"] = cmd
        return types.SimpleNamespace(stdout="TONG: model trai 1 - 15 bot ML\n")

    monkeypatch.setattr(selfplay.subprocess, "run", fake_run)
    sp = {"game_dir": str(tmp_path)}
    selfplay.run_matches(selfplay.with_opponent(sp, tmp_path / "opp.bin"), tmp_path / "o", 1, 5, "t")
    assert seen["cmd"][-2:] == ["--left-model", str(tmp_path / "opp.bin")]
    selfplay.run_matches(sp, tmp_path / "o", 1, 5, "t")
    assert "--left-model" not in seen["cmd"]


def test_split_seeds_covers_every_match_once():
    chunks = selfplay.split_seeds(50, 1000, 12)
    seeds = [s + k for s, n in chunks for k in range(n)]
    assert seeds == list(range(1000, 1050))
    assert len(chunks) == 12
    assert selfplay.split_seeds(3, 7, 12) == [(7, 1), (8, 1), (9, 1)]  # khong tao lo rong


def test_merge_totals_adds_scores():
    lines = ["TONG: model trai 3 - 15 bot ML", "TONG: model trai 10 - 7 bot ML"]
    assert selfplay.merge_totals(lines) == "TONG: model trai 13 - 22 bot ML"
    assert selfplay.merge_totals(["TONG: bot luat 1 - 2 bot ML"]) == "TONG: bot luat 1 - 2 bot ML"


def test_run_matches_runs_seed_ranges_in_parallel_with_model_file(tmp_path, monkeypatch):
    calls = []

    def fake_run(cmd, **kwargs):
        calls.append(
            (cmd[cmd.index("--seed") + 1], cmd[cmd.index("--matches") + 1], kwargs["env"].get("SPIKE_MODEL_FILE"))
        )
        return types.SimpleNamespace(stdout="TONG: bot luat 1 - 15 bot ML\n")

    monkeypatch.setattr(selfplay.subprocess, "run", fake_run)
    sp = selfplay.with_model({"game_dir": str(tmp_path), "workers": 4}, tmp_path / "m.bin")
    total = selfplay.run_matches(sp, tmp_path / "o", 10, 100, "t")
    assert total == "TONG: bot luat 4 - 60 bot ML"
    assert sorted(calls) == [("100", "3", str(tmp_path / "m.bin")), ("103", "3", str(tmp_path / "m.bin")),
                             ("106", "2", str(tmp_path / "m.bin")), ("108", "2", str(tmp_path / "m.bin"))]  # fmt: skip


def test_loop_uses_model_file_and_builds_once_at_the_end(fake_game, monkeypatch):
    """Header kem file .bin: vong lap nap .bin (SPIKE_MODEL_FILE), chi cai header + build mot lan luc cuoi."""
    game, cfg = fake_game
    builds, seen = [], []
    monkeypatch.setattr(selfplay, "build_runner", lambda sp: builds.append(1))

    def fake_export(model, out_dir):
        out = Path(out_dir) / selfplay.HEADER_NAME
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(f"model {Path(model).stem}", encoding="utf-8")
        out.with_suffix(".bin").write_text(f"bin {Path(model).stem}", encoding="utf-8")
        return out

    monkeypatch.setattr(selfplay.export_cpp, "export", fake_export)
    scores = iter([40.0, 45.0, 43.0])

    def fake_score(sp, d):
        seen.append(sp.get("_model_file"))
        return {"pct_diem_thang": next(scores)}

    monkeypatch.setattr(selfplay, "score_ml", fake_score)
    out = selfplay.run(str(cfg), iterations=2)
    assert [h["kept"] for h in out["history"]] == [True, True, False]
    assert seen[0] is None  # model xuat phat: header da bien dich
    assert Path(seen[1]).parent.name == "iter01" and Path(seen[1]).suffix == ".bin"
    assert len(builds) == 2  # dau tien (model xuat phat) + mot lan luc cuoi
    auto = (game / "Source/AI/GeneratedAuto" / selfplay.HEADER_NAME).read_text(encoding="utf-8")
    assert auto == "model train_iter01"
