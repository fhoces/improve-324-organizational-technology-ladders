# Improvement report: Organizational Technology Ladders: Remote Work and Generative AI Adoption

| | |
|---|---|
| Study | Organizational Technology Ladders: Remote Work and Generative AI Adoption |
| Authors | Gregor Schubert, 2026 |
| Version used | arXiv 2608.11626, version 1, dated 13 August 2026, https://arxiv.org/abs/2608.11626 |
| Census score before | 4 of 7 since 25 December 2026: the author's public scores of exposure to generative AI by occupation are the data behind Figure 6; no code published. It was 3 of 7 when this work was done |
| Census score after | 4 of 7, the same as before: code written by the census project, not run on the author's data; mark "our code" |
| Date | 18 December 2026 (searches, code, checks); 21 December 2026 (second check, two corrections, this report) |
| Done by | Claude Opus 5.5 (searches, plan, code and checks) and Claude Opus 5.6 (second check, corrections, report), under the census project's improvement protocol |
| Cost | 7.79 dollars at API list prices: 6.47 for the plan, code and checks of 18 December and 1.32 for the second check. The estimate before the work was 3 to 8 dollars |

## 1. Summary
The paper estimates that firms with 10 percentage points more remote job postings in 2021-2022 later had about 0.4
points more postings asking for generative AI skills (Table II, column 2: 4.06, t statistic 7.35). The author published
no code for it. This work adds Python code from job postings to Table II. The code exists now, though it cannot be run
without a commercial data set.

**The score does not move.** When this work was done, the study stood at 3 of 7, and the code raised it to 4. On 25 December
2026 the census project raised the published score to 4, because the author's public scores of exposure by occupation, written
with others for a companion paper, are the data behind Figure 6 of this paper. Code that cannot run on the author's data
gives no more than 4, so the improvement no longer raises the score. The code did not change.

## 2. What the author published
The paper and its LaTeX source, with no code, no data and no availability statement. Places searched on 18 December 2026:

- GitHub: the author's account (github.com/gschubert, four public repositories) and searches on the title words. Nothing
  for this paper.
- The author's website, its data page and its file store: papers, slides, files of other papers, and two copies of this
  paper. One copy has the same text as the arXiv version. The other, of November 2025, is an earlier text.
- The arXiv source: one LaTeX file, a bibliography, a style file and the figures.
- OSF and Zenodo: no result. Harvard Dataverse: one result, unrelated.
- openICPSR: not searched. The site answered with an error.
- Not opened: the NBER conference copy and the RePEc page.

The author's website does hold one useful file, from a companion paper (Eisfeldt, Schubert, Zhang and Taska): exposure to
generative AI by occupation. It feeds two control variables here.

## 3. What was improved
- `code/s00_occupation.py` joins two public files by occupation: how far a job can be done from home (Dingel and Neiman
  2020) and its exposure to generative AI (the companion paper). It runs on the real files. The result is
  `out/occupation_scores.csv`.
- `code/s01_postings.py` applies the paper's three filters (no staffing companies, no internships, full-time only),
  marks the three periods, and attaches the occupation scores.
- `code/s02_instrument.py` builds the firm variables, the controls and the instrument. The instrument is the average
  2019 teleworkability of the firm's labor markets times the firm's own 2019 teleworkability (Section II.B, p. 13).
- `code/iv.py` and `code/s03_table2.py` estimate the four columns of Table II, with fixed effects, clustered standard
  errors and the first-stage F.
- `out/layout.md` states the postings file the code expects.

## 4. How it was checked
All checks were run by the census project's agents. No check compares with the paper's estimates, because the postings
are not available.

- **Second run: identical.** On 21 December the code of 18 December was run again in a separate copy. The occupation
  table and the test results were identical.
- **Reading against the paper: two errors found and corrected on 21 December.** The filters, periods, instrument,
  controls, fixed effects and clustering of columns 1 and 2 agree with the paper (Sections I.A, I.C, II.B and III.B;
  Table II, p. 51).
  - Columns 3 and 4 lacked a control that the foot of Table II lists, "Firm x Occ. adv. educ. requirements". It is now
    included. On a made-up file, columns 1 and 2 give the same result before and after this change.
  - One occupation, 21-1019 (counselors, all other), had the teleworkability score of a group that does not cover it. It
    now has no score.
- **Occupation table, real files: passed.** The exposure file has 840 occupations. Of these, 753 match the
  teleworkability file exactly, 20 match through a broader group, and 67 have no teleworkability score (mostly residual
  and military occupations). All scores lie between 0 and 1.
- **Execution test on made-up files: passed, 21 of 21 checks.** The test of 18 December had 17. The filters and the
  instrument equal a hand computation. The estimates equal a direct calculation. The one-way and two-way clustered
  errors equal those of a standard statistics library. A planted effect is recovered by the instrument and missed by
  OLS. No estimate from the made-up files is kept.
- **Command line: passed.** `s03_table2.py` finished under its default and under nine other settings on a made-up file.

## 5. What it does not do
- It does not reproduce 4.06 or any other estimate of the paper.
- It covers Table II only. The robustness tables, the mechanism tests, the model, the earnings-call analysis and the
  alternative instrument (commuting time) are not included.
- It does not rebuild the labels that the data vendor supplies: remote, hybrid, generative AI skill, education. The
  code takes them as given columns.

## 6. Choices the paper does not state
All 22 are in `out/choices.tsv`, with the place in the paper and the reason. The ones that matter most:

- Units: remote share from 0 to 1, so the coefficient is the effect of a change of 100 points. The text reads 4.06 this
  way (Section III.B, p. 17), but the table labels the share in percent. Switch: `--units percent`.
- Firms with no 2019 postings: dropped, because the instrument needs 2019 hiring. Switch: `--fill-2019`.
- Industry of a firm: its most common two-digit code in the outcome period.
- Regression weights: none. Switch: `--weights postings`.
- Education control of columns 3 and 4: the share of postings that require an advanced degree. The paper does not define
  it. Switch: `--cell-educ both` adds the college share.
- Exposure to generative AI: the total score of the companion file. Switch: `--exposure core`.

## 7. How to get the data
- Job postings: Lightcast, version of 18 October 2024 (footnote in Section I.A, p. 6). They are commercial, so a licence
  from Lightcast is needed. Nothing was obtained, and no public data can replace them at the firm level.
- Teleworkability by occupation: public, github.com/jdingel/DingelNeiman-workathome. Obtained.
- Exposure to generative AI by occupation: public, github.com/gschubert/website, branch `gh-pages`, file
  `genaiexp_estz_occscores.csv`. Obtained.

The full addresses and checksums are in `inputs/SOURCES.tsv`. Copies of the two public files must be placed in `inputs/`.

Whoever runs the code on the postings can compare with Table II (p. 51):

| | Column 1, OLS | Column 2, IV | Column 3, OLS | Column 4, IV |
|---|---|---|---|---|
| Remote share | 0.35 | 4.06 | 0.05 | 7.11 |
| t statistic | 4.92 | 7.35 | 1.65 | 2.74 |
| Observations | 87,032 | 87,032 | 1,495,607 | 1,314,930 |
| First-stage F | | 417 | | 30 |

The main output matches if column 2 is within 4 percent of 4.06, with the same sign.

## 8. How to run it
Python 3 with pandas and numpy (statsmodels for the test only). Run with Python 3.11.11, pandas 2.2.3, numpy 1.26.4 and
statsmodels 0.14.6.

```
python3 -I code/s00_occupation.py
python3 -I code/s03_table2.py --postings POSTINGS_FILE --out out/table2.csv
python3 -I test/run_tests.py
```

The second needs the Lightcast postings. The other two run without them.

## 9. Files
- original/: none. The author published no code or data for this paper.
- improved/ (the files of this work): `README.md`; `code/`, the five scripts; `out/`, the occupation table, the input
  layout and the choices; `test/`, the test and its result; `inputs/`, the list of sources with addresses and checksums.
