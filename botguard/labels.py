import pandas as pd

BOT_WORDS = "bot|spider|crawler|crawl|slurp"


def make_labels(df):
    """1 = visitor has any request whose user-agent contains a bot word. Training only."""
    flag = df["agent"].str.contains(BOT_WORDS, case=False, regex=True)
    return flag.groupby(df["ip"]).max().astype(int).rename("label")