import argparse
import os
import pandas as pd
from sklearn.model_selection import StratifiedKFold, cross_validate, train_test_split

from .features import FEATURE_COLUMNS, build_features
from .labels import make_labels
from .model import (SEED, evaluate, get_models, make_bundle, rule_baseline, save_bundle)
from .parser import parse_log


def main():
    p = argparse.ArgumentParser()
    p.add_argument("logfile")
    p.add_argument("--max-lines", type=int, default=200_000)
    p.add_argument("--out", default="models/botguard.joblib")
    a = p.parse_args()

    df, n_read = parse_log(a.logfile, max_lines=a.max_lines)
    print(f"Lines read: {n_read} | parsed: {len(df)}")
    X = build_features(df)
    y = make_labels(df).loc[X.index]
    print(f"Visitors: {len(X)} | bots: {y.sum()} ({y.mean():.1%})")

    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=SEED)

    rows = [evaluate("simple rule", y_te, rule_baseline(X_te))]
    fitted = {}
    for name, m in get_models().items():
        m.fit(X_tr, y_tr)
        fitted[name] = m
        rows.append(evaluate(name, y_te, m.predict(X_te)))
    results = pd.DataFrame(rows).set_index("model")
    print("\nTest results:\n", results.round(3).to_string())

    cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
    for name in ["logistic regression", "decision tree", "random forest"]:
        s = cross_validate(get_models()[name], X, y, cv=cv,
                           scoring=["precision", "recall", "f1"])
        print(f"CV {name}: precision {s['test_precision'].mean():.3f} | "
              f"recall {s['test_recall'].mean():.3f} | f1 {s['test_f1'].mean():.3f}")

    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    os.makedirs("reports", exist_ok=True)
    results.to_csv("reports/results.csv")
    save_bundle(make_bundle(fitted["random forest"], X_tr, y_tr, FEATURE_COLUMNS), a.out)
    print("\nSaved model to", a.out)


if __name__ == "__main__":
    main()