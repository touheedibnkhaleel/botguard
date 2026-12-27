import argparse
import hashlib
import secrets
import sys
import pandas as pd

from .features import MIN_REQUESTS, build_features
from .model import explain, load_bundle
from .parser import parse_log


def hash_ip(ip, salt):
    """Pseudonymise an IP. The salt is random per run, so IDs cannot be reversed
    by hashing all IPv4 addresses, and cannot be linked across runs."""
    return hashlib.sha256((salt + ip).encode()).hexdigest()[:12]


def analyze(logfile, model_path, threshold, max_lines, hash_ips):
    df, n_read = parse_log(logfile, max_lines=max_lines)
    rate = len(df) / max(n_read, 1)
    print(f"Lines read: {n_read} | parsed: {len(df)} ({rate:.1%})", file=sys.stderr)
    if rate < 0.9:
        print("WARNING: many lines did not parse. Is this the combined log format?",
              file=sys.stderr)

    bundle = load_bundle(model_path)
    X = build_features(df)[bundle["features"]]
    if X.empty:
        sys.exit(f"No visitors with {MIN_REQUESTS}+ requests found.")

    out = pd.DataFrame({"bot_probability": bundle["model"].predict_proba(X)[:, 1]},
                       index=X.index)
    out["flagged"] = out["bot_probability"] >= threshold
    out["reasons"] = [explain(X.loc[ip], bundle) for ip in out.index]
    out = out.sort_values("bot_probability", ascending=False)
    if hash_ips:
        salt = secrets.token_hex(16)      # random per run, never printed or saved
        out.index = out.index.map(lambda ip: hash_ip(ip, salt))
    return out.rename_axis("visitor")


def main(argv=None):
    p = argparse.ArgumentParser(prog="botguard")
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("analyze", help="flag bot-like visitors in an access log")
    a.add_argument("logfile")
    a.add_argument("--model", default="models/botguard.joblib")
    a.add_argument("--threshold", type=float, default=0.5)
    a.add_argument("--max-lines", type=int, default=None)
    a.add_argument("--top", type=int, default=20)
    a.add_argument("--out", help="write full results to this CSV")
    a.add_argument("--hash-ips", action="store_true",
                   help="replace IPs with random-salted IDs (not linkable across runs)")
    args = p.parse_args(argv)

    res = analyze(args.logfile, args.model, args.threshold, args.max_lines, args.hash_ips)
    print(f"\n{int(res['flagged'].sum())} of {len(res)} visitors flagged "
          f"(threshold {args.threshold}). Review before blocking anything.\n")
    print(res.head(args.top).to_string(max_colwidth=90))
    if args.out:
        res.to_csv(args.out)


if __name__ == "__main__":
    main()