# Improvement of "Organizational Technology Ladders: Remote Work and Generative AI Adoption" (Schubert)

arXiv 2608.11626, version 1, 13 August 2026.

**What was improved, and how it was checked: see the report, [IMPROVEMENT-REPORT.md](IMPROVEMENT-REPORT.md).**

This repository holds the code of one improvement made by the census of quantitative analyses of AI and the US economy.
It holds code, notes, a test and one table of occupation scores computed from public files. It holds no job postings.

| Folder | What it holds | Who wrote it |
|---|---|---|
| `original/` | A README: the author published no code or data, and where we looked | (nothing of the author's to copy) |
| `improved/` | Python code from job postings to Table II, every unstated choice a switch, and a test on made-up files | the census project |

## How to get the data

- **Job postings**: Lightcast, sold by licence (https://lightcast.io/). `improved/out/layout.md` states the columns the code expects.
- **Teleworkability scores** (Dingel and Neiman): public, https://github.com/jdingel/DingelNeiman-workathome.
- **Generative AI exposure scores** (Eisfeldt, Schubert, Zhang and Taska): public, https://github.com/gschubert/website.

Addresses and checksums of the public files are in `improved/inputs/SOURCES.tsv`. Put the two CSV files in `improved/inputs/`.

## Running

Python 3 with pandas and numpy (statsmodels for the test only). From `improved/`:

    python3 -I code/s00_occupation.py      # occupation scores, from the two public files
    python3 -I test/run_tests.py           # made-up files, execution test only

With the postings: `python3 -I code/s03_table2.py --postings FILE --out out/table2.csv` (see `improved/README.md`).
