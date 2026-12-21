# Verification

Three passes, run 2026-12-08. Code is in `verify/`, results in `data/verify/`.

## Pass 1: rebuild from the raw files

- Answer counts, unweighted and weighted, for every variable used, against the Census Bureau's frequency codebooks for 2016 and 2025: 170 of 170 match (`pass1_codebook.py`). Codebooks for 2017 to 2024 were not checked.
- Separate code written from `rules.md`, not importing the study: 300 yearly figures match to machine precision with identical numbers of answers and cases; 30 of 30 verdicts match (`pass1_rebuild.py`).
- Variance by stratified rescaled bootstrap in place of Taylor linearization: standard errors are 0.92 to 1.08 times the study's.
- The 2016 data correction file from Census covers infant feeding items only and does not affect this study.
- Limit of this pass: both versions were written by the same analyst from the same rules, so a mistake in a definition would appear in both.

## Pass 2: against published figures

`pass2_published.py`.

| Source | What was compared | Result |
|---|---|---|
| Leeb and others, 2024 (CDC) | Ten developmental and mental health conditions, ever, 2016 to 2021 | Total rise 2.4 points in both. 66 figures within 0.5 points, ours usually a little lower. Totals for 2016 and 2021 read from the page text; other years from an extracted copy of its table |
| Meng and Wiznitzer, 2024 | Ages 2 to 8, 2021-2022, ever and current | 19.0 and 16.0 published, 18.8 and 15.9 here |
| CDC children's mental health page | Anxiety, depression, behavior, 2023-2024 | Within 0.4 of the whole numbers shown |
| Lebrun-Harris and others, 2022 | Anxiety and depression, 2016 and 2020 | Within 0.3. Figures taken from a search summary of the article |
| Census codebooks | Special health care need, ages 0 to 17, 2016 and 2025 | Exact |
| NHIS (separate survey) | Direction and size, 2019-2020 to 2024-2025 | Asthma flat in both; ADHD and learning disability up by similar amounts |

Not resolved:

- The small gap with the CDC and Lebrun-Harris figures is unexplained. A later reweighted release of the files is a likely reason but was not confirmed.
- A search summary gave 26.2% for special health care needs in 2022-2023 from a federal data brief. These files give 20.8%. The brief refused automated reading, so the figure is neither confirmed nor used.
- Forrest and others (JAMA 2025) report 25.8% (2011) to 31.0% (2023). Their definition could not be read.

## Pass 3: claims and other choices

- `pass3_claims.py` recomputes each figure written in the notebook and README and checks the sentence carries it, plus the statements made in words. Run it after any edit.
- `pass3_robustness.py`: unanswered items handled two other ways, 2020 and 2021 left out, population mix held still, each condition left out in turn. Verdicts for the overall figure and both groups of conditions do not change.
- 2022: the overall figure rose 1.9 points between 2021 and 2022. With a separate jump allowed at 2022 the overall trend is 0.14 points a year (-0.13 to 0.41). Developmental and mental health conditions keep a trend of 0.38 (0.16 to 0.60). This test was added after seeing the results.
- Special health care need also loses its clear trend when the jump is allowed.
- Cerebral palsy meets the rule for a fall, but the trend rests on 2025, when unanswered items for it were at their highest. Treat as unreliable.
- The physical fall happened mainly from 2016 to 2021 and depends heavily on asthma. Physical conditions were up 0.6 points from 2022-2023 to 2024-2025.
- Group comparisons were not in the original rules and are labeled as such.

## Page figures

- `verify/page_check.py` rebuilds the page's yearly, co-occurrence and pair figures from the raw files without the study code: 345 figures agree to rounding.
- Single against multiple conditions was examined after the main results. Under six definitions, including four developmental and learning labels counted as one, the share with two or more rose by 2.3 to 3.5 points and the share with exactly one did not clearly change.
- Change in the share with another condition is described as clear for asthma and developmental delay only (q below 0.05 across eighteen comparisons). Cystic fibrosis has too few reports and shows no figures.
