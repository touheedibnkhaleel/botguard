import re
from itertools import islice
import pandas as pd

LOG_PATTERN = re.compile(
    r'(?P<ip>\S+) \S+ \S+ \[(?P<time>[^\]]+)\] '
    r'"(?P<method>\S+) (?P<path>\S+) [^"]*" '
    r'(?P<status>\d{3}) (?P<bytes>\S+) '
    r'"(?P<referrer>[^"]*)" "(?P<agent>[^"]*)"'
)
COLUMNS = ["ip", "time", "path", "status", "referrer", "agent"]


def parse_lines(lines):
    """Parse an iterable of log lines. Returns (DataFrame, lines_read)."""
    rows, n_read = [], 0
    for line in lines:
        n_read += 1
        m = LOG_PATTERN.match(line)
        if m:
            rows.append(m.groupdict())
    df = pd.DataFrame(rows, columns=COLUMNS + ["method", "bytes"])[COLUMNS]
    if not df.empty:
        df["status"] = df["status"].astype(int)
        df["time"] = pd.to_datetime(df["time"], format="%d/%b/%Y:%H:%M:%S %z", utc=True)
    return df, n_read


def parse_log(path, skip=0, max_lines=None):
    """Read a log file. skip/max_lines let you take any slice of a huge file."""
    stop = None if max_lines is None else skip + max_lines
    with open(path, encoding="utf-8", errors="ignore") as f:
        return parse_lines(islice(f, skip, stop))