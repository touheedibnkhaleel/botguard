from botguard.parser import parse_lines

GOOD = '1.2.3.4 - - [26/Nov/2026:10:15:32 +0500] "GET /login HTTP/1.1" 404 512 "-" "python-requests/2.31"'
BAD = "this is not a log line"


def test_parses_good_line():
    df, n = parse_lines([GOOD])
    assert n == 1 and len(df) == 1
    assert df.loc[0, "ip"] == "1.2.3.4" and df.loc[0, "status"] == 404


def test_skips_bad_line():
    df, n = parse_lines([GOOD, BAD])
    assert n == 2 and len(df) == 1