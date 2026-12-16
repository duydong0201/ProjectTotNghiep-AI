"""Tải log trận từ Firestore (collection `matches`) và đổi sang file replay cho ReplayRunner.

    pip install firebase-admin          # chỉ script này cần
    $env:GOOGLE_APPLICATION_CREDENTIALS = "C:\\secrets\\the-spike\\<key>.json"
    python scripts/pull_firestore_matches.py                  # tải hết về data/raw/firestore/
    python scripts/pull_firestore_matches.py --mode PvE       # chỉ đổi các trận PvE
    python scripts/pull_firestore_matches.py --offline        # đổi lại từ raw/ đã tải, không cần mạng

Kết quả trong --out (mặc định data/raw/firestore, không commit):
    raw/<doc_id>.json        document như trên Firestore (thời gian đổi sang ISO); document định dạng
                             cũ có thêm trường `packets` lấy từ subcollection cùng tên
    replay/<match_id>.json   đầu vào cho ReplayRunner (đã ghép các phần <id>_p2...)
    index.csv                mỗi trận một dòng: số frame, tỉ số ghi nhận, phần thiếu, lỗi

Mô phỏng lại một trận (repo game):
    ReplayRunner.exe --in data/raw/firestore/replay/<match_id>.json --out <thư mục> --right-controller mlbot --tail 600
(--tail: chạy thêm sau thao tác cuối, vì điểm cuối được tính vài tick sau đó)

Key service account là bí mật: chỉ đọc qua --credentials hoặc biến môi trường
GOOGLE_APPLICATION_CREDENTIALS, và phải nằm ngoài repo. Script chỉ đọc Firestore, không ghi gì lên.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from spike_ai.firestore_matches import convert_documents, load_raw_dir, to_plain  # noqa: E402
from spike_ai.paths import ROOT, resolve  # noqa: E402

COLLECTION = "matches"


def find_key(cli_value: str | None) -> Path:
    value = cli_value or os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    if not value:
        sys.exit(
            "Thiếu key service account. Đặt biến môi trường GOOGLE_APPLICATION_CREDENTIALS "
            "hoặc truyền --credentials <đường dẫn key .json>."
        )
    key = Path(value).expanduser().resolve()
    if not key.is_file():
        sys.exit(f"Không thấy file key: {key}")
    if key.is_relative_to(ROOT):
        sys.exit(f"Key đang nằm trong repo ({key}). Chuyển nó ra ngoài repo rồi chạy lại.")
    return key


def download(key: Path) -> dict[str, dict]:
    try:
        import firebase_admin
        from firebase_admin import credentials, firestore
    except ImportError:
        sys.exit("Chưa cài firebase-admin: pip install firebase-admin")

    app = firebase_admin.initialize_app(credentials.Certificate(str(key)), name="pull_firestore_matches")
    try:
        db = firestore.client(app)
        print(f"Đã kết nối project {db.project}, đọc collection '{COLLECTION}'...")
        docs: dict[str, dict] = {}
        for snap in db.collection(COLLECTION).stream():
            doc = snap.to_dict() or {}
            if "Actions" not in doc:
                # Định dạng cũ: thao tác nằm ở subcollection `packets`.
                packets = [{"id": p.id, **(p.to_dict() or {})} for p in snap.reference.collection("packets").stream()]
                if packets:
                    doc["packets"] = packets
            docs[snap.id] = to_plain(doc)
        return docs
    finally:
        firebase_admin.delete_app(app)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--out", default="data/raw/firestore", help="thư mục kết quả (mặc định %(default)s)")
    parser.add_argument("--mode", action="append", help="chỉ đổi trận có mode này (PvE, PvP); lặp lại được")
    parser.add_argument("--credentials", help="đường dẫn key service account (mặc định đọc biến môi trường)")
    parser.add_argument("--offline", action="store_true", help="không tải, chỉ đổi lại từ <out>/raw")
    args = parser.parse_args()

    out = resolve(args.out)
    raw_dir = out / "raw"
    if args.offline:
        if not raw_dir.is_dir():
            sys.exit(f"Chưa có dữ liệu đã tải ở {raw_dir}. Chạy lại không có --offline.")
        docs = load_raw_dir(raw_dir)
    else:
        docs = download(find_key(args.credentials))
        raw_dir.mkdir(parents=True, exist_ok=True)
        for doc_id, doc in docs.items():
            (raw_dir / f"{doc_id}.json").write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        print(f"Đã lưu {len(docs)} document vào {raw_dir}")

    result = convert_documents(docs, out, args.mode)
    incomplete = sum(1 for r in result.rows if r.get("complete") is False)
    print(f"Đã ghi {len(result.written)} file replay vào {out / 'replay'}; index: {out / 'index.csv'}")
    if incomplete:
        print(f"! {incomplete} trận chưa đủ phần hoặc chưa kết thúc (xem cột problems trong index.csv)")
    for match_id, reason in result.skipped.items():
        print(f"! BỎ QUA {match_id}: {reason}")


if __name__ == "__main__":
    main()
