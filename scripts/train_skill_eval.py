"""Train + đánh giá model xếp mức người chơi (Easy / Medium / Hard) - plan 2026-12-13, bước 3, tiêu chí M2.

    python scripts/train_skill_eval.py --data data/skill/sim_players_v1.csv

So 3 cách (chọn cách đơn giản nhất đạt M2: macro-F1 >= 0,80 và lệch 2 mức Easy <-> Hard <= 2%):
  - baseline : 2 ngưỡng trên % điểm thắng trận xếp hạng (ngưỡng chọn trên tập train)
  - logistic : hồi quy logistic đa lớp trên chỉ số đã chuẩn hoá
  - rf       : Random Forest nhỏ
Chia theo NGƯỜI CHƠI giả lập (mỗi người một dòng; tập test tách riêng bằng seed riêng), chọn model bằng
5-fold CV trên tập train, rồi báo trên tập test một lần.
Quy tắc chọn mức (plan 4.2): xác suất lớn nhất < 0,5 thì chọn mức THẤP hơn trong hai mức cao nhất.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from spike_ai.player_skill import FEATURES  # noqa: E402

LEVELS = ["easy", "medium", "hard"]
SPLIT_SEED = 1214  # riêng cho dữ liệu đánh giá người chơi (không liên quan split.salt của model bot)


class ThresholdBaseline:
    """Easy nếu % điểm < a, Hard nếu >= b, còn lại Medium. a, b chọn theo macro-F1 trên tập train."""

    def fit(self, X: pd.DataFrame, y: np.ndarray):
        p = X["pct_points"].to_numpy()
        grid = np.unique(np.quantile(p, np.linspace(0, 1, 61)))
        best = (-1.0, 0.0, 1.0)
        for i, a in enumerate(grid):
            for b in grid[i:]:
                f1 = f1_score(y, self._apply(p, a, b), average="macro")
                if f1 > best[0]:
                    best = (f1, a, b)
        _, self.a, self.b = best
        return self

    @staticmethod
    def _apply(p, a, b):
        return np.where(p < a, 0, np.where(p >= b, 2, 1))

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        return np.eye(3)[self._apply(X["pct_points"].to_numpy(), self.a, self.b)]


def make(name: str):
    if name == "baseline":
        return ThresholdBaseline()
    if name == "logistic":
        return make_pipeline(StandardScaler(), LogisticRegression(C=1.0, max_iter=2000))
    if name == "rf":
        return RandomForestClassifier(n_estimators=200, max_depth=8, min_samples_leaf=5, random_state=42)
    raise ValueError(name)


def decide(proba: np.ndarray) -> np.ndarray:
    """argmax; nếu xác suất lớn nhất < 0,5 thì lấy mức thấp hơn trong hai mức có xác suất cao nhất."""
    top2 = np.argsort(-proba, axis=1)[:, :2]
    pred = top2[:, 0].copy()
    unsure = proba.max(axis=1) < 0.5
    pred[unsure] = top2[unsure].min(axis=1)
    return pred


def scores(y: np.ndarray, pred: np.ndarray) -> dict:
    return {
        "accuracy": round(float(accuracy_score(y, pred)), 3),
        "macro_f1": round(float(f1_score(y, pred, average="macro")), 3),
        "lech_2_muc_pct": round(100.0 * float(np.mean(np.abs(y - pred) == 2)), 2),
        "confusion": confusion_matrix(y, pred, labels=[0, 1, 2]).tolist(),
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default="data/skill/sim_players_v1.csv")
    ap.add_argument("--test-ratio", type=float, default=0.25)
    ap.add_argument("--out-dir", default="models")
    args = ap.parse_args()

    df = pd.read_csv(args.data)
    X = df[FEATURES]
    y = df["label"].map({lv: i for i, lv in enumerate(LEVELS)}).to_numpy()
    tr, te = train_test_split(np.arange(len(df)), test_size=args.test_ratio, random_state=SPLIT_SEED, stratify=y)
    print(f"{len(df)} người chơi giả lập: train {len(tr)}, test {len(te)}; nhãn {df['label'].value_counts().to_dict()}")

    # ---- chọn model bằng 5-fold CV trên train
    cv = StratifiedKFold(5, shuffle=True, random_state=SPLIT_SEED)
    cv_res = {}
    for name in ("baseline", "logistic", "rf"):
        preds = np.zeros(len(tr), dtype=int)
        for a, b in cv.split(tr, y[tr]):
            m = make(name).fit(X.iloc[tr[a]], y[tr[a]])
            preds[b] = decide(m.predict_proba(X.iloc[tr[b]]))
        cv_res[name] = scores(y[tr], preds)
        print(f"CV {name:9s} {cv_res[name]}")

    # ---- báo trên test một lần, mọi model (để so trong đồ án)
    test_res, fitted = {}, {}
    for name in ("baseline", "logistic", "rf"):
        m = make(name).fit(X.iloc[tr], y[tr])
        fitted[name] = m
        proba = m.predict_proba(X.iloc[te])
        test_res[name] = scores(y[te], decide(proba))
        test_res[name]["argmax_macro_f1"] = round(float(f1_score(y[te], proba.argmax(1), average="macro")), 3)
        print(f"TEST {name:9s} {test_res[name]}")

    # chọn: trong các cách đạt M2 trên CV, cách ĐƠN GIẢN NHẤT có macro-F1 CV kém cách tốt nhất không quá 0,01.
    # (Đo 1.200 người 14/12: baseline đạt M2 nhưng kém ~0,03 - không lấy ngưỡng % điểm khi chỉ số kỹ năng
    # giúp rõ rệt; logistic ngang RF thì lấy logistic vì dễ giải thích và xuất sang C++ chỉ là vài mảng số.)
    order = ["baseline", "logistic", "rf"]
    ok = [n for n in order if cv_res[n]["macro_f1"] >= 0.80 and cv_res[n]["lech_2_muc_pct"] <= 2.0]
    best_f1 = max(cv_res[n]["macro_f1"] for n in order)
    near = [n for n in ok if cv_res[n]["macro_f1"] >= best_f1 - 0.01]
    chosen = near[0] if near else max(order, key=lambda n: cv_res[n]["macro_f1"])
    print(f"Chọn: {chosen} ({'đạt M2, gần tốt nhất trên CV' if near else 'chưa đạt M2, lấy macro-F1 CV cao nhất'})")

    # ---- giải thích: hệ số logistic và độ quan trọng RF
    lr = fitted["logistic"][-1]
    coef = pd.DataFrame(lr.coef_.T, index=FEATURES, columns=LEVELS).round(2)
    imp = pd.Series(fitted["rf"].feature_importances_, index=FEATURES).sort_values(ascending=False).round(3)
    print("\nHệ số logistic (trên chỉ số đã chuẩn hoá):\n" + coef.sort_values("hard", ascending=False).to_string())
    print("\nĐộ quan trọng Random Forest:\n" + imp.to_string())
    base = fitted["baseline"]
    print(f"\nNgưỡng baseline: Easy < {base.a:.3f} <= Medium < {base.b:.3f} <= Hard")

    run_dir = Path(args.out_dir) / f"skill_eval_v1_{time.strftime('%Y%m%d-%H%M%S')}"
    run_dir.mkdir(parents=True, exist_ok=True)
    final = make(chosen).fit(X, y)  # model giao cho game: fit lại trên toàn bộ dữ liệu giả lập
    joblib.dump({"model": final, "features": FEATURES, "levels": LEVELS, "kind": chosen}, run_dir / "skill_eval.joblib")
    report = {
        "data": args.data,
        "n": len(df),
        "labels": df["label"].value_counts().to_dict(),
        "cv": cv_res,
        "test": test_res,
        "chosen": chosen,
        "baseline_thresholds": [float(base.a), float(base.b)],
        "rf_importance": imp.to_dict(),
        "logistic_coef": coef.to_dict(),
    }
    if chosen == "logistic":
        sc, lr_final = final[0], final[-1]
        # Xuất dạng số thuần để C++ tính lại: z = (x - mean) / scale; logit = W z + b; softmax.
        report["export"] = {
            "features": FEATURES,
            "mean": sc.mean_.tolist(),
            "scale": sc.scale_.tolist(),
            "coef": lr_final.coef_.tolist(),
            "intercept": lr_final.intercept_.tolist(),
            "levels": LEVELS,
        }
    (run_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nLưu {run_dir}")


if __name__ == "__main__":
    main()
