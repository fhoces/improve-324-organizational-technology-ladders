# Input layout expected by the code

One postings file, CSV (comma separated, header row) or parquet, one row per job posting, from the Lightcast
extract the paper uses (vintage of October 18, 2024; PDF p. 6). Not public.

| column | type | meaning | paper |
|---|---|---|---|
| posting_id | any | posting identifier | |
| firm_id | string | employer identifier (not stated in the paper) | |
| post_date | date YYYY-MM-DD | posting date | PDF p. 9 |
| soc2010 | string XX-XXXX | 6-digit SOC 2010 occupation | PDF p. 6 |
| msa | string | MSA or CBSA code of the posting's location | LaTeX source line 372 |
| naics2 | string | NAICS 2-digit sector of the employer | LaTeX source line 396 |
| staffing | 0/1 | posted by a staffing company (dropped) | PDF p. 6 |
| internship | 0/1 | internship (dropped) | PDF p. 6 |
| fulltime | 0/1 | full-time (others dropped) | PDF p. 6 |
| remote | 0/1 | fully remote | PDF p. 6 |
| hybrid | 0/1 | hybrid | PDF p. 6 |
| genai | 0/1 | Lightcast generative AI skill label | PDF p. 7 |
| college | 0/1 | requires at least a college degree | LaTeX source line 396 |
| advdeg | 0/1 | requires an advanced degree | LaTeX source line 396 |
| skill_datamgmt, skill_ml, skill_dl, skill_ai | 0/1 | technology-skill mentions (data management, machine learning, deep learning, artificial intelligence) | LaTeX source line 396 |

Postings needed: 2019, January 2021 to September 2022, October 2023 to September 2024. Other dates are ignored.
Page numbers are those of the PDF of arXiv 2608.11626v1; "LaTeX source" is the file remoteai_ladder_v2_arxiv.tex of the arXiv source.
