import joblib
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score,
                             confusion_matrix, f1_score, precision_score, recall_score)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler
from sklearn.tree import DecisionTreeClassifier

SEED = 42


def rule_baseline(X):
    """Hand-written rule, fixed BEFORE looking at test results."""
    return ((X["static_share"] < 0.2) & (X["no_referrer_share"] > 0.8)).astype(int)


def get_models():
    return {
        "lazy (always person)": DummyClassifier(strategy="most_frequent"),
        "logistic regression": make_pipeline(
            FunctionTransformer(np.log1p), StandardScaler(),
            LogisticRegression(class_weight="balanced", max_iter=1000, random_state=SEED)),
        "decision tree": DecisionTreeClassifier(
            max_depth=5, class_weight="balanced", random_state=SEED),
        "random forest": RandomForestClassifier(
            n_estimators=200, class_weight="balanced_subsample",
            n_jobs=-1, random_state=SEED),
    }


def evaluate(name, y_true, pred, proba=None):
    tn, fp, fn, tp = confusion_matrix(y_true, pred, labels=[0, 1]).ravel()
    return {
        "model": name,
        "accuracy": accuracy_score(y_true, pred),
        "precision": precision_score(y_true, pred, zero_division=0),
        "recall": recall_score(y_true, pred, zero_division=0),
        "f1": f1_score(y_true, pred, zero_division=0),
        "pr_auc": average_precision_score(y_true, proba) if proba is not None else np.nan,
        "TN": tn, "FP": fp, "FN": fn, "TP": tp,
    }


def make_bundle(model, X_train, y_train, features):
    return {
        "model": model,
        "features": features,
        "reference": X_train.groupby(y_train).median(),     # typical person / bot values
        "importances": dict(zip(features, model.feature_importances_)),
    }


def save_bundle(bundle, path):
    joblib.dump(bundle, path)


def load_bundle(path):
    return joblib.load(path)   # only load model files you created yourself


def explain(row, bundle, k=3):
    """Top features where this visitor is closer to the typical bot than the typical person."""
    ref, imp = bundle["reference"], bundle["importances"]
    out = []
    for f in sorted(imp, key=imp.get, reverse=True):
        v, bot, person = np.log1p(row[f]), np.log1p(ref.loc[1, f]), np.log1p(ref.loc[0, f])
        if abs(v - bot) < abs(v - person):
            out.append(f"{f}={row[f]:.2f} (bot {ref.loc[1, f]:.2f} vs person {ref.loc[0, f]:.2f})")
        if len(out) == k:
            break
    return "; ".join(out)