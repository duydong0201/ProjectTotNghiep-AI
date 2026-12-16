"""Chuyển log trận mà game gửi lên Firestore (collection `matches`) thành file replay cho ReplayRunner.

Module này chỉ dùng thư viện chuẩn để test chạy được khi chưa cài `firebase-admin`.
Phần tải dữ liệu nằm ở `scripts/pull_firestore_matches.py`.

Game đã gửi lên hai định dạng document:

- **có `Actions`** (từ 14/12/2026): mảng thao tác nằm ngay trong document, chỉ số đầu trận ở `Start`,
  tỉ số ở `End`. Trận dài được chia thành nhiều document `<id>`, `<id>_p2`, `<id>_p3`...
  (`part_index`, `has_more_parts`).
- **có `packets`** (13/12/2026): `StartData` / `EndData`, thao tác nằm ở subcollection `packets`
  (`TypeMsg` là `Start` / `Action` / `End`). Script tải về ghép subcollection đó vào trường `packets`.

Mỗi phần tử thao tác có dạng `{"Frame": 140, "Player": {"Action": ..., "Move": ...}, "Bot": {...}}`,
cùng dạng với file đầu vào của `ReplayRunner` (repo game, `Headless/Replay/ReplayFile.h`).
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import math
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

# Đúng thứ tự `enum class FinalIntent` (repo game, Source/Gameplay/FinalIntent.h).
FINAL_INTENTS = (
    "None",
    "Jump",
    "Spike",
    "Feint",
    "Block",
    "Bump",
    "Slide",
    "Set",
    "Serve",
    "SpikeLight",
    "SpikeMedium",
    "SpikeStrong",
    "PrepareAttackServe",
    "LaunchAttackServe",
)
MOVES = ("None", "Left", "Right")
SIDES = ("Player", "Bot")
# Thứ tự chỉ số mà ReplayFile đọc: stats.player = [atk, def, spd, jump].
STAT_KEYS = ("atk", "def", "speed", "jump")
# Ngưỡng frame của ReplayFile (kMaxFrame).
MAX_FRAME = 2_000_000
# Cấu hình trận mà ReplayRunner cần để mô phỏng lại khớp (game gửi kèm ở document phần 1).
CONFIG_KEYS = ("seed", "keep_slowmo", "spike_assist", "game_version", "bot_level", "bot_model")
_SEED_MAX = 2**32 - 1

_PART_SUFFIX = re.compile(r"^(?P<base>.+)_p(?P<index>\d+)$")

INDEX_COLUMNS = (
    "match_id",
    "user_id",
    "mode",
    "seed",
    "parts",
    "complete",
    "end_reason",
    "frames",
    "first_frame",
    "last_frame",
    "player_actions",
    "player_moves",
    "bot_actions",
    "bot_moves",
    "score_player",
    "score_bot",
    "started_at_utc",
    "replay_file",
    "problems",
)


class MatchError(ValueError):
    """Document hỏng tới mức không dựng lại được trận (tên hành động lạ, frame trùng...)."""


@dataclass
class Match:
    match_id: str
    user_id: str | None
    mode: str | None
    frames: list[dict[str, Any]]
    start: dict[str, Any] | None
    end: dict[str, Any] | None
    parts: int
    complete: bool
    end_reason: str | None
    started_at_utc: str | None
    problems: list[str] = field(default_factory=list)
    config: dict[str, Any] = field(default_factory=dict)


def to_plain(value: Any) -> Any:
    """Đổi kiểu của Firestore (thời gian, tuple...) sang kiểu ghi được ra JSON."""
    if isinstance(value, dt.datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=dt.timezone.utc)
        return value.astimezone(dt.timezone.utc).isoformat().replace("+00:00", "Z")
    if isinstance(value, Mapping):
        return {str(k): to_plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_plain(v) for v in value]
    return value


def split_doc_id(doc_id: str) -> tuple[str, int | None]:
    """`abc_p2` -> (`abc`, 2); `abc` -> (`abc`, None)."""
    m = _PART_SUFFIX.match(doc_id)
    if m is None:
        return doc_id, None
    return m.group("base"), int(m.group("index"))


def group_documents(docs: Mapping[str, Mapping[str, Any]]) -> dict[str, list[tuple[str, Mapping[str, Any]]]]:
    """Gom các document thuộc cùng một trận (`<id>`, `<id>_p2`...), giữ thứ tự id tăng dần."""
    groups: dict[str, list[tuple[str, Mapping[str, Any]]]] = {}
    for doc_id in sorted(docs):
        base, _ = split_doc_id(doc_id)
        groups.setdefault(base, []).append((doc_id, docs[doc_id]))
    return groups


def _part_index(doc_id: str, doc: Mapping[str, Any]) -> int:
    value = doc.get("part_index")
    if isinstance(value, int) and not isinstance(value, bool):
        return value
    _, suffix = split_doc_id(doc_id)
    return suffix if suffix is not None else 1


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _clean_side(raw: Any, where: str) -> dict[str, Any]:
    if raw is None:
        return {"Action": "None", "Move": "None"}
    if not isinstance(raw, Mapping):
        raise MatchError(f"{where}: phải là object {{Action, Move}}")
    action = raw.get("Action") or "None"
    move = raw.get("Move") or "None"
    if action not in FINAL_INTENTS:
        raise MatchError(f"{where}: Action {action!r} không có trong FinalIntent")
    if move not in MOVES:
        raise MatchError(f"{where}: Move {move!r} phải là None/Left/Right")
    out: dict[str, Any] = {"Action": action, "Move": move}
    move_x = raw.get("MoveX")
    if move_x is not None:
        if not _is_number(move_x):
            raise MatchError(f"{where}: MoveX {move_x!r} phải là số")
        out["MoveX"] = move_x
    return out


def _is_empty_side(side: Mapping[str, Any]) -> bool:
    return side["Action"] == "None" and side["Move"] == "None" and not side.get("MoveX")


def _clean_frame(raw: Any, where: str) -> dict[str, Any]:
    if not isinstance(raw, Mapping):
        raise MatchError(f"{where}: phần tử thao tác phải là object")
    frame = raw.get("Frame")
    if not isinstance(frame, int) or isinstance(frame, bool):
        raise MatchError(f"{where}: thiếu Frame kiểu số nguyên")
    if frame < 0 or frame > MAX_FRAME:
        raise MatchError(f"{where}: Frame {frame} ngoài khoảng 0..{MAX_FRAME}")
    out: dict[str, Any] = {"Frame": frame}
    for side in SIDES:
        out[side] = _clean_side(raw.get(side), f"{where} (Frame {frame}, {side})")
    return out


def _packets_of(doc: Mapping[str, Any], type_msg: str) -> list[Mapping[str, Any]]:
    packets = doc.get("packets") or []
    return [p for p in sorted(packets, key=lambda p: str(p.get("id", ""))) if p.get("TypeMsg") == type_msg]


def _actions_of(doc_id: str, doc: Mapping[str, Any]) -> list[Any]:
    if "Actions" in doc:
        actions = doc["Actions"]
        if not isinstance(actions, list):
            raise MatchError(f"{doc_id}: Actions phải là mảng")
        return actions
    actions: list[Any] = []
    for packet in _packets_of(doc, "Action"):
        data = packet.get("Data")
        if not isinstance(data, list):
            raise MatchError(f"{doc_id}: packet {packet.get('id')} có Data không phải mảng")
        actions.extend(data)
    return actions


def _start_of(doc: Mapping[str, Any]) -> Any:
    if doc.get("Start") is not None:
        return doc["Start"]
    if doc.get("StartData") is not None:
        return doc["StartData"]
    packets = _packets_of(doc, "Start")
    return packets[0].get("Data") if packets else None


def _end_of(doc: Mapping[str, Any]) -> Any:
    if doc.get("End") is not None:
        return doc["End"]
    if doc.get("EndData") is not None:
        return doc["EndData"]
    packets = _packets_of(doc, "End")
    return packets[-1].get("Data") if packets else None


def _is_last_part(doc: Mapping[str, Any]) -> bool:
    if "has_more_parts" in doc:
        return doc["has_more_parts"] is False
    # Định dạng packets không chia phần; trận đã kết thúc khi status == "ended".
    return doc.get("status", "ended") == "ended"


def merge_parts(match_id: str, parts: Iterable[tuple[str, Mapping[str, Any]]]) -> Match:
    """Ghép các document của một trận thành một `Match`, kiểm tra từng thao tác.

    Lỗi không dựng lại được trận thì ném `MatchError`; chuyện nhỏ hơn (thiếu phần, lệch số frame,
    trận chưa kết thúc) ghi vào `Match.problems`.
    """
    ordered = sorted(parts, key=lambda p: _part_index(*p))
    if not ordered:
        raise MatchError(f"{match_id}: không có document nào")
    problems: list[str] = []

    indexes = [_part_index(doc_id, doc) for doc_id, doc in ordered]
    if len(set(indexes)) != len(indexes):
        raise MatchError(f"{match_id}: trùng part_index {indexes}")
    expected = list(range(1, len(indexes) + 1))
    if indexes != expected:
        problems.append(f"thiếu phần: có {indexes}, cần {expected}")

    frames: list[dict[str, Any]] = []
    seen: dict[int, str] = {}
    for doc_id, doc in ordered:
        actions = _actions_of(doc_id, doc)
        count = doc.get("event_frame_count", doc.get("total_event_frames"))
        if isinstance(count, int) and count != len(actions):
            problems.append(f"{doc_id}: event_frame_count={count} nhưng có {len(actions)} thao tác")
        for i, raw in enumerate(actions):
            frame = _clean_frame(raw, f"{doc_id}[{i}]")
            previous = seen.get(frame["Frame"])
            if previous is not None:
                raise MatchError(f"{doc_id}[{i}]: Frame {frame['Frame']} trùng với {previous}")
            seen[frame["Frame"]] = f"{doc_id}[{i}]"
            frames.append(frame)
    frames.sort(key=lambda f: f["Frame"])

    first, last = ordered[0][1], ordered[-1][1]
    start = next((s for s in (_start_of(d) for _, d in ordered) if s is not None), None)
    end = next((e for e in (_end_of(d) for _, d in reversed(ordered)) if e is not None), None)
    complete = _is_last_part(last) and not any(p.startswith("thiếu phần") for p in problems)
    if not _is_last_part(last):
        problems.append("phần cuối còn has_more_parts=true (trận chưa gửi hết)")

    config = _config_of(ordered, problems)

    user_ids = {d.get("user_id") for _, d in ordered if d.get("user_id")}
    if len(user_ids) > 1:
        problems.append(f"các phần có user_id khác nhau: {sorted(user_ids)}")

    return Match(
        match_id=match_id,
        user_id=first.get("user_id"),
        mode=first.get("mode"),
        frames=frames,
        start=to_plain(start) if isinstance(start, Mapping) else None,
        end=to_plain(end) if isinstance(end, Mapping) else None,
        parts=len(ordered),
        complete=complete,
        end_reason=last.get("end_reason") or last.get("status"),
        started_at_utc=to_plain(first.get("started_at_utc")),
        problems=problems,
        config=config,
    )


def _config_of(ordered: list[tuple[str, Mapping[str, Any]]], problems: list[str]) -> dict[str, Any]:
    """Lấy cấu hình trận từ phần đầu tiên có trường đó; kiểm tra kiểu và báo khi các phần ghi khác nhau."""
    config: dict[str, Any] = {}
    for key in CONFIG_KEYS:
        values = [d[key] for _, d in ordered if d.get(key) is not None]
        if not values:
            continue
        value = values[0]
        if any(v != value for v in values[1:]):
            problems.append(f"các phần ghi {key} khác nhau: {values}")
        if key == "seed" and not (isinstance(value, int) and not isinstance(value, bool) and 0 <= value <= _SEED_MAX):
            problems.append(f"seed {value!r} không phải số nguyên 0..{_SEED_MAX}, bỏ qua")
            continue
        if key in ("keep_slowmo", "spike_assist") and not isinstance(value, bool):
            problems.append(f"{key} {value!r} không phải true/false, bỏ qua")
            continue
        config[key] = value
    return config


def _stats(start: Mapping[str, Any] | None, side: str) -> list[float] | None:
    if not start or not isinstance(start.get(side), Mapping):
        return None
    values = [start[side].get(k) for k in STAT_KEYS]
    if all(isinstance(v, (int, float)) and not isinstance(v, bool) and v > 0 for v in values):
        return values
    return None


def _score(end: Mapping[str, Any] | None, side: str) -> int | None:
    if not end or not isinstance(end.get(side), Mapping):
        return None
    score = end[side].get("score")
    return score if isinstance(score, int) and not isinstance(score, bool) else None


def to_replay(match: Match) -> dict[str, Any]:
    """File đầu vào cho ReplayRunner. Bỏ các phía không có thao tác (ReplayFile hiểu thiếu là None/None).

    `seed`, `keep_slowmo`, `spike_assist`, `game_version` chỉ có khi game gửi lên; thiếu `seed` thì
    ReplayRunner cảnh báo và dùng seed mặc định (không mô phỏng lại khớp được).
    """
    stats = {side.lower(): s for side in SIDES if (s := _stats(match.start, side)) is not None}
    frames = []
    for frame in match.frames:
        out: dict[str, Any] = {"Frame": frame["Frame"]}
        for side in SIDES:
            if not _is_empty_side(frame[side]):
                out[side] = frame[side]
        if len(out) > 1:
            frames.append(out)
    replay: dict[str, Any] = {
        "version": 1,
        "source": "firestore",
        "match_id": match.match_id,
        "player_id": match.user_id,
        "opponent_id": "BOT" if match.mode == "PvE" else None,
        "mode": match.mode,
        **match.config,
        "complete": match.complete,
        "end_reason": match.end_reason,
        "recorded_score": [_score(match.end, "Player"), _score(match.end, "Bot")],
    }
    if stats:
        replay["stats"] = stats
    replay["frames"] = frames
    return replay


def summary_row(match: Match, replay_file: str = "") -> dict[str, Any]:
    def count(side: str, key: str) -> int:
        return sum(1 for f in match.frames if f[side][key] != "None")

    return {
        "match_id": match.match_id,
        "user_id": match.user_id,
        "mode": match.mode,
        "seed": match.config.get("seed"),
        "parts": match.parts,
        "complete": match.complete,
        "end_reason": match.end_reason,
        "frames": len(match.frames),
        "first_frame": match.frames[0]["Frame"] if match.frames else None,
        "last_frame": match.frames[-1]["Frame"] if match.frames else None,
        "player_actions": count("Player", "Action"),
        "player_moves": count("Player", "Move"),
        "bot_actions": count("Bot", "Action"),
        "bot_moves": count("Bot", "Move"),
        "score_player": _score(match.end, "Player"),
        "score_bot": _score(match.end, "Bot"),
        "started_at_utc": match.started_at_utc,
        "replay_file": replay_file,
        "problems": "; ".join(match.problems),
    }


@dataclass
class ConvertResult:
    written: list[Path]
    skipped: dict[str, str]
    rows: list[dict[str, Any]]


def convert_documents(
    docs: Mapping[str, Mapping[str, Any]], out_dir: Path, modes: Iterable[str] | None = None
) -> ConvertResult:
    """Ghép, kiểm tra và ghi `replay/<match_id>.json` + `index.csv` vào `out_dir`.

    `modes` lọc theo trường `mode` (ví dụ {"PvE"}); `None` là lấy hết. Trận hỏng không dừng cả lượt,
    chỉ được ghi vào `index.csv` với cột `problems`.
    """
    wanted = set(modes) if modes is not None else None
    replay_dir = out_dir / "replay"
    replay_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    skipped: dict[str, str] = {}
    rows: list[dict[str, Any]] = []
    for match_id, parts in group_documents(docs).items():
        mode = parts[0][1].get("mode")
        if wanted is not None and mode not in wanted:
            continue
        try:
            match = merge_parts(match_id, parts)
        except MatchError as err:
            skipped[match_id] = str(err)
            rows.append({"match_id": match_id, "mode": mode, "problems": f"BỎ QUA: {err}"})
            continue
        path = replay_dir / f"{match_id}.json"
        path.write_text(json.dumps(to_replay(match), ensure_ascii=False), encoding="utf-8")
        written.append(path)
        rows.append(summary_row(match, path.relative_to(out_dir).as_posix()))

    with (out_dir / "index.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=INDEX_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow({k: "" if row.get(k) is None else row.get(k) for k in INDEX_COLUMNS})
    return ConvertResult(written=written, skipped=skipped, rows=rows)


def load_raw_dir(raw_dir: Path) -> dict[str, dict[str, Any]]:
    """Đọc lại các document đã tải (`raw/<doc_id>.json`) để chuyển đổi mà không cần mạng."""
    return {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted(raw_dir.glob("*.json"))}
