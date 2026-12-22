"""Step 0. Occupation table on SOC 2010 6-digit codes, from two public files.

Teleworkability T_o: Dingel and Neiman (2020), file onet_teleworkable_blscodes.csv (OES codes, 0 or 1 and
some fractions). Generative AI exposure: Eisfeldt, Schubert, Zhang and Taska, the author's public file
genaiexp_estz_occscores.csv (SOC 2010). Paper: PDF p. 7 (exposure), 268 to 272 (teleworkability).

Codes of the exposure file absent from the Dingel and Neiman file are matched to a Dingel and Neiman
aggregate code that shares the first six characters (XX-XXX), only when one
such aggregate exists and its title covers the code (NO_MATCH below), or through three explicit pairs (EXPLICIT). See out/choices.tsv.

Run: python3 -I code/s00_occupation.py [--exposure total|core]   (writes out/occupation_scores.csv)
"""
import argparse
import os
import sys

import pandas as pd

# SOC 2010 codes split or merged differently in the OES codes of the Dingel and Neiman file, mapped by the
# titles printed in that file: 53-1048 "First-Line Supervisors of Transportation and Material Moving Workers,
# Except Aircraft Cargo Handling Supervisors"; 25-3097 "Teachers and Instructors, All Other, Except Substitute
# Teachers".
EXPLICIT = {"53-1021": "53-1048", "53-1031": "53-1048", "25-3099": "25-3097"}
# Codes that share six characters with an aggregate whose title does not cover them: 21-1018 is "Substance Abuse,
# Behavioral Disorder, and Mental Health Counselors" (21-1011 and 21-1014), not 21-1019, counselors, all other.
NO_MATCH = {"21-1019"}

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def build(dn_path, ex_path, exposure="total"):
    dn = pd.read_csv(dn_path, dtype={"OCC_CODE": str})
    ex = pd.read_csv(ex_path, dtype={"soc2010": str})
    tele = dict(zip(dn["OCC_CODE"], dn["teleworkable"].astype(float)))
    dn_only = sorted(set(tele) - set(ex["soc2010"]))
    rows, how = [], []
    for code in ex["soc2010"]:
        if code in tele:
            rows.append(tele[code]); how.append("exact"); continue
        hit = EXPLICIT.get(code)
        for k in (() if hit or code in NO_MATCH else (6,)):
            cands = [c for c in dn_only if c[:k] == code[:k]]
            if len(cands) == 1:
                hit = cands[0]; break
        rows.append(tele[hit] if hit else float("nan"))
        how.append(("aggregate " + hit) if hit else "none")
    out = pd.DataFrame({
        "soc2010": ex["soc2010"],
        "teleworkable": rows,
        "genai_exposure": ex["genaiexp_estz_" + exposure],
        "tele_match": how,
    })
    # Dingel and Neiman codes that are not in the exposure file and were not used as an aggregate: keep them,
    # with no exposure, so postings coded to them still get a teleworkability value.
    used = {h.split(" ", 1)[1] for h in how if h.startswith("aggregate")}
    extra = [c for c in dn_only if c not in used]
    if extra:
        out = pd.concat([out, pd.DataFrame({"soc2010": extra, "teleworkable": [tele[c] for c in extra],
                                            "genai_exposure": float("nan"), "tele_match": "dn only"})])
    return out.reset_index(drop=True)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--exposure", default="total", choices=["total", "core"])
    p.add_argument("--out", default=os.path.join(ROOT, "out", "occupation_scores.csv"))
    a = p.parse_args(argv)
    t = build(os.path.join(ROOT, "inputs", "onet_teleworkable_blscodes.csv"),
              os.path.join(ROOT, "inputs", "genaiexp_estz_occscores.csv"), a.exposure)
    t.to_csv(a.out, index=False)
    m = t["tele_match"].str.split(" ").str[0].value_counts().to_dict()
    print("codes", len(t), "teleworkability match", m,
          "teleworkability missing", int(t["teleworkable"].isna().sum()),
          "exposure missing", int(t["genai_exposure"].isna().sum()),
          "teleworkability in [0,1]", bool(t["teleworkable"].dropna().between(0, 1).all()),
          "exposure in [0,1]", bool(t["genai_exposure"].dropna().between(0, 1).all()))


if __name__ == "__main__":
    sys.exit(main())
