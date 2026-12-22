"""Step 3. Table II of the paper: columns (1) OLS and (2) IV at the firm level; columns (3) OLS and (4) IV at
the firm-by-occupation level (last tier).

Run on the Lightcast extract (not public):
  python3 -I code/s03_table2.py --postings <file> [--units fraction|percent] [--remote remote_or_hybrid|
      remote_only|hybrid_only] [--weights none|postings] [--fill-2019] [--min-post 10] [--exposure total|core]
      [--skip-cells] [--cell-educ advdeg|both] [--out out/table2.csv]
Outcome: 100 x generative AI share of p2324 postings. Regressor: remote share of p2122 postings, as a
fraction (--units fraction, the default: the coefficient is the pp effect of a 100 pp change, as the text
reads it, PDF p. 17) or in percent (--units percent, as the table header labels it).
"""
import argparse
import importlib.util
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


s00, s01, s02, iv = (_load(n) for n in ("s00_occupation", "s01_postings", "s02_instrument", "iv"))

FIRM_CONTROLS = ["tele_2324", "exp_2324", "college_2324", "advdeg_2324",
                 "skill_datamgmt_19", "skill_ml_19", "skill_dl_19", "skill_ai_19",
                 "rw_19", "tele_19", "exp_19", "mkt_rw_19", "mkt_tele_19"]
# Table II footer, columns (3) and (4): "Firm x Occ. adv. educ. requirements"
CELL_CONTROLS = {"advdeg": ["advdeg_2324"], "both": ["advdeg_2324", "college_2324"]}


def run(postings, occ, units="fraction", remote_def="remote_or_hybrid", weights="none", fill_2019=False,
        min_post=10, cells=True, cell_educ="advdeg"):
    p = s01.prepare(postings, occ, remote_def)
    f = s02.firm_table(p, min_post=min_post, fill_2019=fill_2019).reset_index()
    scale = 100.0 if units == "percent" else 1.0
    f["y"] = 100.0 * f["genai_2324"]
    f["x"] = scale * f["rw_2122"]
    wcol = "n_2324" if weights == "postings" else None
    # columns (1) and (2) on the same firms (Table I and II print one N for both)
    keep = f.dropna(subset=["y", "x", "z", "naics2"] + FIRM_CONTROLS)
    rows = [("(1) firm OLS", iv.fit(keep, "y", "x", None, FIRM_CONTROLS, ["naics2"], ["firm_id"], wcol)),
            ("(2) firm IV", iv.fit(keep, "y", "x", "z", FIRM_CONTROLS, ["naics2"], ["firm_id"], wcol))]
    if cells:
        c = s02.cell_table(p, f.set_index("firm_id"))
        c["y"] = 100.0 * c["genai_2324"]
        c["x"] = scale * c["rw_2122"]
        cc = CELL_CONTROLS[cell_educ]
        cw = "n_2324" if weights == "postings" else None
        rows.append(("(3) cell OLS", iv.fit(c, "y", "x", None, cc, ["firm_id", "soc2010"],
                                             ["firm_id", "soc2010"], cw)))
        rows.append(("(4) cell IV", iv.fit(c, "y", "x", "z", cc, ["firm_id", "soc2010"],
                                            ["firm_id", "soc2010"], cw)))
    t = pd.DataFrame([dict(column=k, **v) for k, v in rows])
    return t, f


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    a.add_argument("--postings", required=True)
    a.add_argument("--units", default="fraction", choices=["fraction", "percent"])
    a.add_argument("--remote", default="remote_or_hybrid", choices=["remote_or_hybrid", "remote_only", "hybrid_only"])
    a.add_argument("--weights", default="none", choices=["none", "postings"])
    a.add_argument("--fill-2019", action="store_true")
    a.add_argument("--min-post", type=int, default=10)
    a.add_argument("--exposure", default="total", choices=["total", "core"])
    a.add_argument("--skip-cells", action="store_true")
    a.add_argument("--cell-educ", default="advdeg", choices=["advdeg", "both"])
    a.add_argument("--out", default=os.path.join(ROOT, "out", "table2.csv"))
    o = a.parse_args(argv)
    occ = s00.build(os.path.join(ROOT, "inputs", "onet_teleworkable_blscodes.csv"),
                    os.path.join(ROOT, "inputs", "genaiexp_estz_occscores.csv"), o.exposure)
    t, _ = run(s01.read_postings(o.postings), occ, o.units, o.remote, o.weights, o.fill_2019, o.min_post,
               not o.skip_cells, o.cell_educ)
    t.to_csv(o.out, index=False)
    print("written", o.out)


if __name__ == "__main__":
    sys.exit(main())
