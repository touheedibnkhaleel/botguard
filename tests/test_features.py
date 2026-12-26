import pandas as pd
from botguard.features import FEATURE_COLUMNS, build_features


def make_df():
    t = pd.to_datetime(["2026-01-01 10:00:00", "2026-01-01 10:00:10", "2026-01-01 10:00:30"], utc=True)
    return pd.DataFrame({
        "ip": ["a"] * 3 + ["b"],
        "time": list(t) + [t[0]],
        "path": ["/p1", "/p2", "/image/1", "/p1"],
        "status": [200, 404, 200, 200],
        "referrer": ["-", "-", "http://x", "-"],
        "agent": ["x"] * 4,
    })


def test_one_row_per_visitor_with_enough_requests():
    f = build_features(make_df(), min_requests=3)
    assert list(f.index) == ["a"]          # b has only 1 request
    assert list(f.columns) == FEATURE_COLUMNS


def test_values():
    f = build_features(make_df(), min_requests=3).loc["a"]
    assert f["request_count"] == 3 and f["unique_pages"] == 3
    assert abs(f["error_share"] - 1 / 3) < 1e-9
    assert abs(f["static_share"] - 1 / 3) < 1e-9
    assert f["avg_gap_seconds"] == 15