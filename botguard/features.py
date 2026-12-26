import pandas as pd

MIN_REQUESTS = 3
STATIC_PREFIXES = ("/image/", "/static/", "/settings/logo")
STATIC_EXT = r"\.(?:jpe?g|png|gif|svg|ico|css|js|woff2?)(?:$|[?&])"

FEATURE_COLUMNS = [
    "request_count", "unique_pages", "error_share", "no_referrer_share",
    "static_share", "requests_per_minute", "avg_gap_seconds", "gap_std_seconds",
]


def build_features(df, min_requests=MIN_REQUESTS):
    """One row per visitor (IP). The user-agent is deliberately NOT used."""
    d = df[["ip", "time", "path", "status", "referrer"]].sort_values(["ip", "time"]).copy()
    d["is_error"] = d["status"].between(400, 599)
    d["no_referrer"] = d["referrer"].eq("-")
    d["is_static"] = (d["path"].str.startswith(STATIC_PREFIXES)
                      | d["path"].str.contains(STATIC_EXT, case=False, regex=True))
    d["gap"] = d.groupby("ip")["time"].diff().dt.total_seconds()

    g = d.groupby("ip")
    feat = pd.DataFrame({
        "request_count": g.size(),
        "unique_pages": g["path"].nunique(),
        "error_share": g["is_error"].mean(),
        "no_referrer_share": g["no_referrer"].mean(),
        "static_share": g["is_static"].mean(),
        "avg_gap_seconds": g["gap"].mean(),
        "gap_std_seconds": g["gap"].std(),
    })
    span_min = ((g["time"].max() - g["time"].min()).dt.total_seconds() / 60).clip(lower=1)
    feat["requests_per_minute"] = feat["request_count"] / span_min

    feat = feat[feat["request_count"] >= min_requests]
    return feat[FEATURE_COLUMNS].dropna()