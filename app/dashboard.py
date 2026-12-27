import io
import pandas as pd
import streamlit as st
import secrets
from botguard.cli import hash_ip
from botguard.features import build_features
from botguard.model import explain, load_bundle
from botguard.parser import parse_lines

st.title("BotGuard")
st.caption("Flags bot-like visitors from an access log. It never blocks anything.")

up = st.file_uploader("Upload an access log", type=["log", "txt"])
threshold = st.slider("Bot probability threshold", 0.1, 0.9, 0.5, 0.05)
mask = st.checkbox("Hash IP addresses", value=True)

if up:
    df, n = parse_lines(io.TextIOWrapper(up, encoding="utf-8", errors="ignore"))
    st.write(f"Lines read: {n} | parsed: {len(df)}")
    bundle = load_bundle("models/botguard.joblib")
    X = build_features(df)[bundle["features"]]
    res = pd.DataFrame({"bot_probability": bundle["model"].predict_proba(X)[:, 1]}, index=X.index)
    res["reasons"] = [explain(X.loc[i], bundle) for i in res.index]
    res = res.sort_values("bot_probability", ascending=False)
    if mask:
        salt = secrets.token_hex(16)
        res.index = res.index.map(lambda ip: hash_ip(ip, salt))
    flagged = res[res["bot_probability"] >= threshold]
    st.metric("Flagged visitors", f"{len(flagged)} of {len(res)}")
    st.dataframe(flagged)