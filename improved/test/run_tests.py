"""Tests on MADE-UP files only. Writes passed or failed per check to test/RESULT.txt and nothing else.
No estimate from these files is printed, logged or saved.

Run: python3 -I test/run_tests.py
"""
import importlib.util
import os
import sys
import tempfile

import numpy as np
import pandas as pd

TEST = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TEST)
CODE = os.path.join(ROOT, "code")


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(CODE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


s00, s01, s02, iv, s03 = (_load(n) for n in ("s00_occupation", "s01_postings", "s02_instrument", "iv", "s03_table2"))
HEADER = "# MADE UP, FOR EXECUTION ONLY\n"
results = []


def check(name, ok):
    results.append((name, "passed" if bool(ok) else "failed"))


def write_madeup(df, path):
    with open(path, "w") as fh:
        fh.write(HEADER)
        df.to_csv(fh, index=False)


def read_madeup(path):
    with open(path) as fh:
        assert fh.readline() == HEADER
        return pd.read_csv(fh, dtype={"firm_id": str, "soc2010": str, "msa": str, "naics2": str})


BASE = dict(staffing=0, internship=0, fulltime=1, remote=0, hybrid=0, genai=0, college=0, advdeg=0,
            skill_datamgmt=0, skill_ml=0, skill_dl=0, skill_ai=0, naics2="51")


def tiny_instrument_case():
    """Two firms, two MSAs, two occupations (teleworkable 1 and 0); instrument computed by hand."""
    occ = pd.DataFrame({"soc2010": ["A", "B"], "teleworkable": [1.0, 0.0], "genai_exposure": [0.5, 0.1]})
    rows = []
    # firm 1 in 2019: 3 postings in m1 (A, A, B), 1 in m2 (A). Firm 2 in 2019: 2 in m2 (B, B).
    for fid, msa, soc in [("1", "m1", "A"), ("1", "m1", "A"), ("1", "m1", "B"), ("1", "m2", "A"),
                          ("2", "m2", "B"), ("2", "m2", "B")]:
        rows.append(dict(BASE, posting_id=len(rows), firm_id=fid, msa=msa, soc2010=soc, post_date="2019-05-01"))
    for fid in ("1", "2"):
        for i in range(10):
            rows.append(dict(BASE, posting_id=len(rows), firm_id=fid, msa="m1", soc2010="A", post_date="2024-01-15"))
            rows.append(dict(BASE, posting_id=len(rows), firm_id=fid, msa="m1", soc2010="A", post_date="2022-03-01"))
    # rows that the filters must drop
    rows.append(dict(BASE, posting_id=len(rows), firm_id="1", msa="m1", soc2010="B", post_date="2024-01-15", staffing=1))
    rows.append(dict(BASE, posting_id=len(rows), firm_id="1", msa="m1", soc2010="B", post_date="2024-01-15", internship=1))
    rows.append(dict(BASE, posting_id=len(rows), firm_id="1", msa="m1", soc2010="B", post_date="2024-01-15", fulltime=0))
    rows.append(dict(BASE, posting_id=len(rows), firm_id="1", msa="m1", soc2010="B", post_date="2022-11-01"))
    df = pd.DataFrame(rows)
    path = os.path.join(tmp, "tiny.csv")
    write_madeup(df, path)
    p = s01.prepare(read_madeup(path), occ)
    f = s02.firm_table(p, min_post=10)
    # by hand: T_m1 = 2/3, T_m2 = 1/3 (A, B, B). Firm 1: phi = 3/4, 1/4; T_f = 3/4. Firm 2: phi_m2 = 1; T_f = 0.
    L1 = 0.75 * (2 / 3) + 0.25 * (1 / 3)
    check("filters drop staffing, internship, part-time and Q4 2022 rows", len(p) == len(df) - 4)
    check("instrument equals the hand computation (firm 1)", abs(f.loc["1", "z"] - L1 * 0.75) < 1e-12)
    check("instrument equals the hand computation (firm 2)", abs(f.loc["2", "z"]) < 1e-12
          and abs(f.loc["2", "mkt_tele_19"] - 1 / 3) < 1e-12)
    check("uninteracted terms kept as controls", abs(f.loc["1", "mkt_tele_19"] - L1) < 1e-12
          and abs(f.loc["1", "tele_19"] - 0.75) < 1e-12)
    f9 = s02.firm_table(p, min_post=11)
    check("at-least-N postings rule", len(f) == 2 and len(f9) == 0)


def estimator_against_statsmodels():
    import statsmodels.api as sm
    rng = np.random.default_rng(1)
    n = 600
    d = pd.DataFrame({"g": rng.integers(0, 6, n).astype(str), "c1": rng.normal(size=n), "z": rng.normal(size=n)})
    d["firm_id"] = np.arange(n).astype(str)
    d["x"] = d["z"] + 0.5 * d["c1"] + rng.normal(size=n)
    d["y"] = 2 * d["x"] + d["c1"] + rng.normal(size=n)
    X = pd.get_dummies(d["g"], drop_first=False, dtype=float).join(d[["x", "c1"]])
    m = sm.OLS(d["y"], X).fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(d["firm_id"])[0]})
    r = iv.fit(d, "y", "x", None, ["c1"], ["g"], ["firm_id"])
    check("OLS slope equals statsmodels with dummies", abs(r["coef"] - m.params["x"]) < 1e-8)
    check("OLS clustered error equals statsmodels (CR1)", abs(r["se"] - m.bse["x"]) / m.bse["x"] < 1e-6)
    # 2SLS slope by explicit projection with dummies
    Z = pd.get_dummies(d["g"], dtype=float).join(d[["z", "c1"]]).to_numpy()
    Xm = X.to_numpy()
    Pz = Z @ np.linalg.pinv(Z.T @ Z) @ Z.T
    b = np.linalg.solve(Xm.T @ Pz @ Xm, Xm.T @ Pz @ d["y"].to_numpy())
    r2 = iv.fit(d, "y", "x", "z", ["c1"], ["g"], ["firm_id"])
    check("IV slope equals explicit 2SLS with dummies", abs(r2["coef"] - b[list(X.columns).index("x")]) < 1e-8)
    # two-way clustered error, no fixed effects, the constant given as a control
    from statsmodels.stats.sandwich_covariance import cov_cluster_2groups
    d["one"], d["h"] = 1.0, rng.integers(0, 25, n)
    d["k"] = rng.integers(0, 40, n)
    m2 = sm.OLS(d["y"], d[["x", "one", "c1"]]).fit()
    v = cov_cluster_2groups(m2, d["h"].to_numpy(), d["k"].to_numpy(), use_correction=True)[0]
    r3 = iv.fit(d, "y", "x", None, ["one", "c1"], [], ["h", "k"])
    check("two-way clustered error equals statsmodels", abs(r3["se"] - v[0, 0] ** 0.5) / r3["se"] < 1e-6)


def cell_controls_case():
    """Columns 3 and 4: the cell education shares enter, and the IV slope equals an explicit 2SLS with dummies."""
    rng = np.random.default_rng(3)
    socs = ["A", "B", "C", "D", "E"]
    occ = pd.DataFrame({"soc2010": socs, "teleworkable": [1.0, 0.0, 1.0, 0.0, 0.5], "genai_exposure": 0.3})
    n = 24000
    d = pd.DataFrame(dict(BASE, firm_id=rng.integers(0, 40, n).astype(str), msa=rng.integers(0, 5, n).astype(str),
                          soc2010=rng.choice(socs, n), post_date=rng.choice(["2019-06-01", "2022-03-01", "2024-03-01"], n)))
    for c, s in (("remote", 0.3), ("genai", 0.2), ("advdeg", 0.2), ("college", 0.4)):
        d[c] = (rng.random(n) < s).astype(int)
    p = s01.prepare(d, occ)
    f = s02.firm_table(p)
    c = s02.cell_table(p, f)
    h = p[(p.period == "p2324") & (p.firm_id == "7") & (p.soc2010 == "C")]
    row = c[(c.firm_id == "7") & (c.soc2010 == "C")].iloc[0]
    check("cell education shares equal a direct count", abs(row["advdeg_2324"] - h["advdeg"].sum() / len(h)) < 1e-12
          and abs(row["college_2324"] - h["college"].sum() / len(h)) < 1e-12)
    for name in ("advdeg", "both"):
        ctl = s03.CELL_CONTROLS[name]
        t, _ = s03.run(d, occ, cell_educ=name)
        D = pd.concat([pd.get_dummies(c["firm_id"], dtype=float),
                       pd.get_dummies(c["soc2010"], prefix="o", dtype=float).iloc[:, 1:], c[ctl]], axis=1).to_numpy()
        X, Z = np.column_stack([c["rw_2122"], D]), np.column_stack([c["z"], D])
        b = np.linalg.solve(Z.T @ X, Z.T @ (100.0 * c["genai_2324"].to_numpy()))[0]
        got = t.set_index("column").loc["(4) cell IV", "coef"]
        check("cell IV with the education control (" + name + ") equals explicit 2SLS with dummies",
              abs(got - b) < 1e-6 * max(1, abs(b)))


def planted_effect():
    """Made-up postings with a planted effect of 4 (pp per 100 pp) and a confounder that biases OLS."""
    rng = np.random.default_rng(7)
    rng_adv = np.random.default_rng(8)
    occ_real = s00.build(os.path.join(ROOT, "inputs", "onet_teleworkable_blscodes.csv"),
                         os.path.join(ROOT, "inputs", "genaiexp_estz_occscores.csv"))
    occ = occ_real.dropna(subset=["teleworkable", "genai_exposure"])
    occ = occ[occ["teleworkable"].isin([0.0, 1.0])]
    tel = occ[occ.teleworkable == 1].sample(20, random_state=1)
    non = occ[occ.teleworkable == 0].sample(20, random_state=2)
    occ = pd.concat([tel, non]).reset_index(drop=True)
    beta = 4.0
    n_f, n_m = 3000, 30
    q = rng.uniform(0.1, 0.9, n_m)
    pf = rng.uniform(0.1, 0.9, n_f)
    u = rng.normal(size=n_f)
    naics = rng.choice(["11", "31", "42", "51", "52", "54", "62", "72"], n_f)
    msas = [rng.choice(n_m, rng.integers(1, 4), replace=False) for _ in range(n_f)]
    telec, nonc = tel["soc2010"].to_numpy(), non["soc2010"].to_numpy()
    expo = dict(zip(occ.soc2010, occ.genai_exposure))
    tvec = dict(zip(occ.soc2010, occ.teleworkable))

    def draw(fid, k, date):
        m = rng.choice(msas[fid], k)
        is_t = rng.random(k) < pf[fid]
        soc = np.where(is_t, rng.choice(telec, k), rng.choice(nonc, k))
        return pd.DataFrame(dict(BASE, firm_id=str(fid), msa=m.astype(str), soc2010=soc, post_date=date))

    # 2019: firm postings plus other employers' postings in each MSA (they set the MSA teleworkability)
    p19 = [draw(i, 40, "2019-06-01") for i in range(n_f)]
    for m in range(n_m):
        k = 400
        is_t = rng.random(k) < q[m]
        p19.append(pd.DataFrame(dict(BASE, firm_id="bg" + str(m), msa=str(m), post_date="2019-06-01",
                                     soc2010=np.where(is_t, rng.choice(telec, k), rng.choice(nonc, k)))))
    p19 = pd.concat(p19, ignore_index=True)
    pre = s01.prepare(p19, occ_real)
    f19 = s02.firm_table(pd.concat([pre.assign(period="p2324"), pre]), min_post=1)
    L = f19["mkt_tele_19"].reindex([str(i) for i in range(n_f)]).to_numpy()
    Tf = f19["tele_19"].reindex([str(i) for i in range(n_f)]).to_numpy()
    Lc = L - np.nanmean(L)

    later = []
    for i in range(n_f):
        for date, k in (("2022-03-01", 60), ("2024-03-01", 100)):
            d = draw(i, k, date)
            To = d["soc2010"].map(tvec).to_numpy()
            r = np.clip(0.2 + 2.5 * Lc[i] * To - 0.08 * u[i] + 0.1 * Tf[i], 0.01, 0.95)
            if date.startswith("2022"):
                d["remote"] = (rng.random(k) < r).astype(int)
            else:
                g = np.clip(0.02 + beta / 100 * r + 0.015 * u[i] + 0.03 * d["soc2010"].map(expo).to_numpy(), 0, 1)
                d["genai"] = (rng.random(k) < g).astype(int)
                d["college"] = (rng.random(k) < 0.4).astype(int)
                d["advdeg"] = (rng_adv.random(k) < 0.1).astype(int)
            d["naics2"] = naics[i]
            later.append(d)
    allp = pd.concat([p19] + later, ignore_index=True)
    allp["posting_id"] = np.arange(len(allp))
    allp.loc[allp["firm_id"].str.startswith("bg"), "naics2"] = "99"
    path = os.path.join(tmp, "madeup_postings.csv")
    write_madeup(allp, path)
    t, f = s03.run(read_madeup(path), occ_real)
    t = t.set_index("column")
    lo, hi = lambda r: r["coef"] - 1.96 * r["se"], lambda r: r["coef"] + 1.96 * r["se"]
    r2, r1 = t.loc["(2) firm IV"], t.loc["(1) firm OLS"]
    check("whole chain runs end to end on made-up postings (columns 1 to 4)", len(t) == 4 and t["coef"].notna().all())
    check("firm IV: planted effect inside the 95 percent interval", lo(r2) <= beta <= hi(r2))
    check("firm OLS: planted effect outside the 95 percent interval (confounder planted)", not (lo(r1) <= beta <= hi(r1)))
    check("firm IV: first-stage F above 23.1", r2["first_stage_F"] > 23.1)
    r4 = t.loc["(4) cell IV"]
    check("cell IV: planted effect inside the 95 percent interval", lo(r4) <= beta <= hi(r4))
    check("cell IV: first-stage F above 10", r4["first_stage_F"] > 10)
    check("cell IV sample not larger than cell OLS sample", r4["n"] <= t.loc["(3) cell OLS", "n"])
    tp, _ = s03.run(read_madeup(path), occ_real, units="percent", cells=False)
    check("units switch divides the coefficient by 100",
          abs(tp.set_index("column").loc["(2) firm IV", "coef"] * 100 - r2["coef"]) < 1e-8 * max(1, abs(r2["coef"])))
    tw, _ = s03.run(read_madeup(path), occ_real, weights="postings", cells=False)
    check("weights switch runs", tw["coef"].notna().all())


with tempfile.TemporaryDirectory() as tmp:
    for fn in (tiny_instrument_case, estimator_against_statsmodels, cell_controls_case, planted_effect):
        try:
            fn()
        except Exception as e:  # report the failure without any value from the files
            check(fn.__name__ + " raised " + type(e).__name__, False)

with open(os.path.join(TEST, "RESULT.txt"), "w") as fh:
    fh.write("Tests on made-up files (MADE UP, FOR EXECUTION ONLY). Results as passed or failed only.\n")
    for name, res in results:
        fh.write(f"{res}\t{name}\n")
print(open(os.path.join(TEST, "RESULT.txt")).read())
