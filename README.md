# Sliding Mode Control in Robotics: A Fifty-Year Review and Tutorial Since Utkin — data and code

Companion repository of the review article by Claudio Urrea (Department of Electrical Engineering, Faculty of Engineering, University of Santiago of Chile, Las Sophoras 165, Estación Central, Santiago 9170020, Chile):

Urrea, C. Sliding Mode Control in Robotics: A Fifty-Year Review and Tutorial Since Utkin. *Mathematics* **2027**, *15*, 123. https://doi.org/10.3390/math0004753140

## Contents
| Folder | Content |
|---|---|
| `data/` | Table S1 (synthesis set, 311 works), Table S2 (flow of records), Table S3 (excluded records with reasons, 6464), Table S4 (mapping corpus 2016–2026, 5931 works, and pre-2016 historical canon, 79 works), Tables S5–S9 (revision: class-specific odds ratios and sensitivity analyses; blind codings of two samples of 60 records; keyword indicators; tutorial sweeps; full-text calibration of the experimental indicator, 80 articles), `blind_coding_author_60.csv`, `blind_coding_author_r1_60.csv`, `fulltext_calibration.csv`, `r1_corpus.json`, `r1_abstracts.json`, File S1 (search strategies and record counts), Files S2a and S2b (PRISMA 2020 checklists) |
| `protocol/` | Review protocol with dated amendments (in Spanish, as written before screening) |
| `code/rs2/` | Record merging and deduplication, rule-based screening, citation chasing, canon checks and recall estimate |
| `code/rs3/` | Text normalization, screening/eligibility rules, coding and blind-coding agreement (Cohen's kappa) |
| `code/rs4/` | Trends, co-occurrence, validation models (logistic regression), robustness tests |
| `code/rs5/` | Figures (Palatino-type font, true minus sign) and consistency checks of the manuscript |
| `code/rs6/` | Checks of the numbers and statements of the manuscript against the coded corpus |
| `code/r1/` | Analyses of the revised article (v1.1): class-specific odds ratios, homogeneity, calibration and misclassification analyses (`r1_corpus.py`); keyword indicators of implementation, chattering, event-triggered execution and applications (`r1_abstracts.py`); check of every added number against the manuscript (`r1_verify.py`); supplementary Tables S5–S9 (`build_tables_S5_S9.py`); marked version of the manuscript (`mark_changes.py`) |
| `tutorial/` | Two-link arm tutorial. Part 1: 4 controllers × 3 sampling periods × 2 noise levels (108 runs). Part 2 (v1.1): explicit and implicit discretizations of three laws, 6 sampling periods and 5 noise amplitudes (282 runs). Results and tables |
| `figures/` | Figures of the article (PDF), named after their number in the article: `Figure_01_PRISMA` … `Figure_10_discretization` |

## Reproducing the tutorial
```
pip install -r requirements.txt
python tutorial/smc_tutorial.py          # writes tutorial_raw.json (deterministic seeds)
python tutorial/tutorial_tabla_fig.py     # Table 9 values and Figure 9
python tutorial/smc_discretization.py     # part 2: writes discretization_raw.json (282 runs)
python tutorial/discretization_tabla_fig.py   # Table 10 values and Figure 10
```
Pure Python for the simulation (no external solver). Runtime: about 10 s (part 1) and 40 s (part 2) on 2 cores.

## Reproducing the corpus statistics
```
python code/reproduce_from_S4.py data/Table_S4.csv [Manuscript.tex]
```
Regenerates from Table S4 alone the corpus figures reported in the article (corpus size, shares, validation rates, Wilson intervals, adjusted odds ratios, strict core, platform counts, chattering techniques, code mentions). With the LaTeX source of the article as second argument, every printed value is also checked against the text.

Class-specific, calibration and sensitivity analyses (v1.1):
```
python code/r1/r1_corpus.py data/Table_S4.csv data/blind_coding_author_60.csv data/fulltext_calibration.csv data/blind_coding_author_r1_60.csv r1_corpus.json
python code/r1/r1_verify.py Manuscript.tex data/r1_corpus.json data/r1_abstracts.json tutorial/discretization_raw.json tutorial/Table_10_discretization.csv
```
`r1_corpus.py` regenerates the class-specific odds ratios (Table 4 of the article), the homogeneity tests, the calibration of the experimental indicator against the two full-text samples (`data/fulltext_calibration.csv`: predictive values and false-omission rates by group, corrected prevalence and corrected odds ratio with their intervals), the agreement of the time-guarantee and integral labels with the two blind codings (Cohen's kappa), and the misclassification analyses. `r1_verify.py` checks every number of these analyses against the text of the article.

The indicators obtained by keyword search of abstracts (Figure 6, Table S7 and the discretization indicator; `code/r1/r1_abstracts.py`) need the abstracts, which cannot be redistributed. Their output is released as `data/r1_abstracts.json`, and the identifiers and DOIs of Table S4 allow the records to be retrieved.

## Notes
- Coding was done on titles, author keywords, and abstracts; see Section 2 of the article.
- The raw Web of Science and Scopus exports are not redistributed because of database license terms. Tables S1, S3 and S4 give identifiers and DOIs to retrieve every record.
- `code/rs2`–`code/rs6` document the full pipeline. They read the raw exports and intermediate files from a working folder (`./work` at the top of each script), which is not included.

## Licenses
Code: MIT (`LICENSE`). Data and figures: CC BY 4.0 (`LICENSE-DATA.md`).

## Citation
See `CITATION.cff`. Article: https://doi.org/10.3390/math0004753140. Data and code DOI: https://doi.org/10.6084/m9.figshare.34989193. Repository: https://github.com/ClaudioUrrea/smc-robotics-review.

## Versions
- v1.2: version of the published article. File S1 gives all the search strings and the record counts of Table S2; the PRISMA checklists, the row and column labels of Tables S2 and S5–S9, the category names of the coded variables in Tables S1, S3, and S4 (a one-to-one renaming: no record changes category), and the labels of Figures 1–3, 6, 7, 9, and 10 are those of the published article and its Supplementary Materials; the text checks follow the published wording. No number changes and no record changes category with respect to v1.1; the old and new category names are listed in the release notes of v1.2.
- v1.1: adds `code/r1/`, part 2 of the tutorial, Tables S5–S9 and Figure 10. Figure files and tutorial tables are named after their number in the article.
- v1.0: first release.
