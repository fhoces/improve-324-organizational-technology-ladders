"""Step 1. Postings: filters, the three periods, occupation scores attached.

Input: one postings file (CSV or parquet), one row per job posting, columns in out/layout.md.
Paper: filters PDF p. 6; periods PDF p. 9; remote = fully remote or hybrid,
PDF p. 6.

Periods (inclusive dates):
  p19   2019-01-01 to 2019-12-31   (instrument and 2019 controls)
  p2122 2021-01-01 to 2022-09-30   (regressor; Q4 2022 left out, PDF p. 9)
  p2324 2023-10-01 to 2024-09-30   (outcome and 2024 controls, PDF p. 17)
"""
import pandas as pd

PERIODS = {
    "p19": ("2019-01-01", "2019-12-31"),
    "p2122": ("2021-01-01", "2022-09-30"),
    "p2324": ("2023-10-01", "2024-09-30"),
}
FLAGS = ["staffing", "internship", "fulltime", "remote", "hybrid", "genai", "college", "advdeg",
         "skill_datamgmt", "skill_ml", "skill_dl", "skill_ai"]


def read_postings(path):
    if str(path).endswith(".parquet"):
        df = pd.read_parquet(path)
    else:
        df = pd.read_csv(path, dtype={"firm_id": str, "soc2010": str, "msa": str, "naics2": str},
                         comment=None)
    return df


def prepare(df, occ, remote_def="remote_or_hybrid"):
    """Apply the three filters, tag periods, attach T_o and exposure. Returns postings in the three periods."""
    df = df.copy()
    for c in FLAGS:
        df[c] = df[c].astype(int)
    df = df[(df["staffing"] == 0) & (df["internship"] == 0) & (df["fulltime"] == 1)]
    d = pd.to_datetime(df["post_date"])
    df["period"] = None
    for name, (lo, hi) in PERIODS.items():
        df.loc[(d >= lo) & (d <= hi), "period"] = name
    df = df[df["period"].notna()]
    if remote_def == "remote_or_hybrid":
        df["rw"] = ((df["remote"] == 1) | (df["hybrid"] == 1)).astype(float)
    elif remote_def == "remote_only":
        df["rw"] = df["remote"].astype(float)
    elif remote_def == "hybrid_only":
        df["rw"] = df["hybrid"].astype(float)
    else:
        raise ValueError(remote_def)
    o = occ[["soc2010", "teleworkable", "genai_exposure"]]
    df = df.merge(o, on="soc2010", how="left")
    return df
