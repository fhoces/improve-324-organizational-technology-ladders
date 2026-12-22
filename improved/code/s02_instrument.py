"""Step 2. Firm-level variables, the instrument and the controls.

Instrument (LaTeX source line 369): Z_f = (sum_m phi_fm,2019 * T_m,2019) * T_f,2019, where
  T_m,2019   mean Dingel and Neiman teleworkability of all 2019 postings in MSA m (all firms),
  phi_fm,2019 firm f's share of its 2019 postings in MSA m,
  T_f,2019   mean teleworkability of firm f's 2019 postings.
The two uninteracted terms enter as controls (PDF p. 14).
Controls (LaTeX source line 396): from p2324, firm teleworkability, exposure, college share, advanced degree share;
from 2019, the four technology-skill shares, the remote share, teleworkability and exposure; and the
firm's 2019 hiring-weighted MSA remote share and MSA teleworkability (the latter = the instrument's first
term). NAICS 2-digit fixed effects.
Firm-by-occupation instrument (LaTeX source line 385): Z_fo = (sum_m phi_fm,2019 T_m,2019) * T_o.

Shares are 0 to 1 here; the outcome is put in percent (100 x share) in s03, as the table header says.
Teleworkability and exposure means are taken over postings with a value (codes with no score are left out).
"""
import numpy as np
import pandas as pd


def _mean(df, keys, col):
    return df.dropna(subset=[col]).groupby(keys)[col].mean()


def firm_table(p, min_post=10, fill_2019=False):
    """p: output of s01.prepare. Returns one row per firm in the sample, with y, x, z and controls."""
    p19 = p[p["period"] == "p19"]
    p2122 = p[p["period"] == "p2122"]
    p2324 = p[p["period"] == "p2324"]

    # sample: firms with at least min_post postings in p2324 (PDF p. 9)
    n24 = p2324.groupby("firm_id").size()
    sample = n24[n24 >= min_post].index
    f = n24[n24 >= min_post].rename("n_2324").to_frame()
    f.index.name = "firm_id"
    f["genai_2324"] = p2324.groupby("firm_id")["genai"].mean()
    f["rw_2122"] = p2122.groupby("firm_id")["rw"].mean()
    f["tele_2324"] = _mean(p2324, "firm_id", "teleworkable")
    f["exp_2324"] = _mean(p2324, "firm_id", "genai_exposure")
    f["college_2324"] = p2324.groupby("firm_id")["college"].mean()
    f["advdeg_2324"] = p2324.groupby("firm_id")["advdeg"].mean()
    # industry: the firm's modal NAICS 2-digit code over p2324 postings (unstated in the paper)
    f["naics2"] = p2324.groupby("firm_id")["naics2"].agg(lambda s: s.mode().iloc[0] if s.notna().any() else np.nan)

    g19 = p19.groupby("firm_id")
    for s in ["skill_datamgmt", "skill_ml", "skill_dl", "skill_ai"]:
        f[s + "_19"] = g19[s].mean()
    f["rw_19"] = g19["rw"].mean()
    f["tele_19"] = _mean(p19, "firm_id", "teleworkable")
    f["exp_19"] = _mean(p19, "firm_id", "genai_exposure")

    # MSA means over all 2019 postings, then firm hiring weights phi_fm
    msa_tele = _mean(p19, "msa", "teleworkable").rename("T_m")
    msa_rw = p19.groupby("msa")["rw"].mean().rename("R_m")
    w = p19.groupby(["firm_id", "msa"]).size().rename("n").reset_index()
    w["phi"] = w["n"] / w.groupby("firm_id")["n"].transform("sum")
    w = w.join(msa_tele, on="msa").join(msa_rw, on="msa")
    # phi renormalised over MSAs that have a T_m
    wt = w.dropna(subset=["T_m"])
    f["mkt_tele_19"] = (wt["phi"] * wt["T_m"]).groupby(wt["firm_id"]).sum() / wt.groupby("firm_id")["phi"].sum()
    f["mkt_rw_19"] = (w["phi"] * w["R_m"]).groupby(w["firm_id"]).sum()

    if fill_2019:
        cols19 = [c for c in f.columns if c.endswith("_19")]
        f[cols19] = f[cols19].fillna(0.0)

    f["z"] = f["mkt_tele_19"] * f["tele_19"]
    # pandas gives an empty frame the index of the first Series assigned to it: keep the sample firms only
    return f[f.index.isin(sample)]


def cell_table(p, firms, min_cell=1):
    """Firm-by-occupation cells of the sample firms with postings in p2324 (column 3), with x, Z_fo and the
    education shares of the cell. firms: every firm that meets the at-least-10 rule."""
    p2122 = p[p["period"] == "p2122"]
    p2324 = p[(p["period"] == "p2324") & p["firm_id"].isin(firms.index)]
    g = p2324.groupby(["firm_id", "soc2010"])
    c = pd.DataFrame({"n_2324": g.size(), "genai_2324": g["genai"].mean()})
    c = c[c["n_2324"] >= min_cell]
    # "Firm x Occ. adv. educ. requirements" of Table II, columns (3) and (4), outcome period
    c["advdeg_2324"] = g["advdeg"].mean()
    c["college_2324"] = g["college"].mean()
    c["rw_2122"] = p2122.groupby(["firm_id", "soc2010"])["rw"].mean()
    tele_o = p.dropna(subset=["teleworkable"]).groupby("soc2010")["teleworkable"].first()
    c = c.join(tele_o.rename("T_o"), on="soc2010")
    c = c.join(firms["mkt_tele_19"], on="firm_id")
    c["z"] = c["mkt_tele_19"] * c["T_o"]
    return c.reset_index()
