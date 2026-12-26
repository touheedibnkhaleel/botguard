import argparse
import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split

from .features import FEATURE_COLUMNS, build_features
from .labels import make_labels
from .model import (SEED, evaluate, get_models, make_bundle, rule_baseline, save_bundle)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("logfile")
    p.add_argument("--max-lines", type=int, default=200_000)
    p.add_argument("--out", default="models/botguard.joblib")
    a = p.parse_args()

    df, n_read = parse_and_report(a.logfile, a.max_lines)
    X = build_features(df)
    y = make_labels(df).loc[X.index]
    print(f"Visitors: {len(X)} | bots: {y.sum()} ({y.mean():.1%})")

    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=SEED)

    rows, fitted = [], {}
    rows.append(evaluate("rule baseline", y_te, rule_baseline(X_te)))
    for name, m in get_models().items():
        m.fit(X_tr, y_tr)
        fitted[name] = m
        rows.append(evaluate(name, y_te, m.predict(X_te), m.predict_proba(X_te)[:, 1]))
    results = pd.DataFrame(rows).set_index("model")
    print("\nTest results:\n", results.round(3).to_string())

    # 5-fold cross-validation (more reliable than one split)
    cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
    for name in ["logistic regression", "decision tree", "random forest"]:
        s = cross_validate(get_models()[name], X, y, cv=cv,
                           scoring=["precision", "recall", "f1"])
        print(f"CV {name}: precision {s['test_precision'].mean():.3f} | "
              f"recall {s['test_recall'].mean():.3f} | f1 {s['test_f1'].mean():.3f}")

    # Threshold experiment on the forest
    rf = fitted["random forest"]
    proba = rf.predict_proba(X_te)[:, 1]
    print("\nThreshold experiment (random forest):")
    print(pd.DataFrame([evaluate(f"t={t}", y_te, (proba >= t).astype(int), proba)
                        for t in (0.3, 0.5, 0.7)]).set_index("model")
          .round(3)[["precision", "recall", "f1", "FP", "FN"]])

    # Feature importance plot + saved model
    os.makedirs("reports", exist_ok=True)
    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    imp = pd.Series(rf.feature_importances_, index=FEATURE_COLUMNS).sort_values()
    imp.plot.barh(title="Random forest feature importance")
    plt.tight_layout(); plt.savefig("reports/feature_importance.png", dpi=150)
    results.to_csv("reports/results.csv")
    save_bundle(make_bundle(rf, X_tr, y_tr, FEATURE_COLUMNS), a.out)
    print("\nSaved model to", a.out)


def parse_and_report(path, max_lines):
    from .parser import parse_log
    df, n_read = parse_log(path, max_lines=max_lines)
    print(f"Lines read: {n_read} | matched: {len(df)} ({len(df) / max(n_read, 1):.2%})")
    return df, n_read


if __name__ == "__main__":
    main()