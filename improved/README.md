# Organizational Technology Ladders (Schubert, arXiv 2608.11626v1): code for Table II

Code written from the paper by the census project (Claude Opus 5.5), 18 December 2026. The author
published no code or data. The chain needs the Lightcast job postings, which are commercial: it cannot be run
here. The occupation block runs on public files.

## Scripts (code/)

- s00_occupation.py: occupation table on SOC 2010 codes, teleworkability (Dingel and Neiman 2020) and
  generative AI exposure (the author's public file for Eisfeldt, Schubert, Zhang and Taska). Runs on public data:
  `python3 -I code/s00_occupation.py` writes out/occupation_scores.csv.
- s01_postings.py: the three filters, the three periods, the remote definition, the occupation scores attached.
- s02_instrument.py: firm variables, the instrument Z_f = (sum_m phi_fm T_m) x T_f (2019), the two uninteracted
  terms and the other controls; firm-by-occupation cells and Z_fo.
- iv.py: OLS and just-identified 2SLS with absorbed fixed effects, one-way and two-way clustered errors, first-stage F.
- s03_table2.py: Table II, columns (1) and (2) at the firm level, (3) and (4) at the firm-by-occupation level.

## How to run (with the extract)

    python3 -I code/s03_table2.py --postings <file.csv or file.parquet> --out out/table2.csv

Switches: `--units fraction|percent` (default fraction: the coefficient is the pp effect of a 100 pp change, as
the text reads 4.06), `--remote remote_or_hybrid|remote_only|hybrid_only`, `--weights none|postings`,
`--fill-2019` (keep firms with no 2019 postings, their 2019 variables set to 0), `--min-post 10`,
`--exposure total|core`, `--cell-educ advdeg|both` (education control of columns 3 and 4), `--skip-cells`. Each choice and its place in the paper is in out/choices.tsv.

Input layout: out/layout.md. Target for a holder of the data: column (2), 4.06 (t 7.35), 87,032 firms, KP F 417;
column (4), 7.11 (t 2.74), 1,314,930 cells, KP F 30. Match rule: 4.06 within 4 percent, same sign.

## Inputs (not in this repository; inputs/SOURCES.tsv has address, date, sha256)

- onet_teleworkable_blscodes.csv: Dingel and Neiman, public, github.com/jdingel/DingelNeiman-workathome.
- genaiexp_estz_occscores.csv: the author's public exposure scores, github.com/gschubert/website (gh-pages).
- arxiv-src/: the paper's LaTeX source from arXiv (no code or data inside).
- author-site/: the two copies of the paper on the author's site (not read by the code).
- Lightcast postings: commercial, from Lightcast under a licence; not here.

## Tests (test/)

`python3 -I test/run_tests.py` builds made-up files in a temporary folder (header "MADE UP, FOR EXECUTION ONLY"),
checks the filters and the instrument against a hand computation, the estimator against statsmodels and an explicit
2SLS, the education control of columns 3 and 4, and recovers a planted effect with a planted confounder. The made-up files are deleted with the temporary
folder at the end of the run and are not kept. Results: test/RESULT.txt, passed or failed only.
The two-way clustered error is checked against statsmodels.

Corrected on 2026-12-21 (Opus 5.6): the education control of columns 3 and 4 was missing, and occupation 21-1019 had
the score of an aggregate that does not cover it. Report: [IMPROVEMENT-REPORT.md](../IMPROVEMENT-REPORT.md).
