# More US Children Now Live With Multiple Chronic Conditions

How many US children ages 3 to 17 are reported to have a chronic condition, how that changed from 2016 to 2025, and whether the rise is in children with one condition or with several. The analysis is in [`notebooks/chronic_illness_rise.ipynb`](notebooks/chronic_illness_rise.ipynb).

**[See the page](https://acorvin.github.io/multiple-chronic-conditions/)**

## The problem

I wanted to know whether more children in the United States are living with a chronic illness than before. A single total can hide whether the rise is in physical conditions, in developmental and mental health conditions, or in children who have several at once. I also wanted rules for what counts as a rise written down before I saw any figure.

## What I did

I took the National Survey of Children's Health for 2016 to 2025 and counted eighteen conditions that parents were asked about in the same words in all ten years: eight physical and ten developmental or mental health. I compared the average of 2016 and 2017 with the average of 2024 and 2025 using the survey weights, and fitted a trend through the ten yearly estimates. A change counted as a rise only when its 95% interval excluded zero and the trend agreed after correcting for the number of comparisons. I wrote those rules on December 8, 2026, before computing any figure, in [`docs/rules.md`](docs/rules.md). The comparison of one condition with several was added after I had seen the main results.

I then checked the work three ways: rebuilding every headline figure from the raw files with separately written code, comparing against figures published by the CDC and others, and recomputing every number written in the notebook and page. The passes are in [`docs/verification.md`](docs/verification.md).

## What it found

- The share of children with at least one of the eighteen conditions went from 29.1% in 2016 and 2017 to 32.3% in 2024 and 2025, about 18.0 million children at the start and 20.0 million at the end.
- The net increase is among children with two or more conditions. Their share rose from 14.1% to 17.5%, or from 8.7 million to 10.8 million children, while the share with exactly one stayed at 15.0% and 14.9%.
- Developmental and mental health conditions went from 20.7% to 25.8%. The physical conditions that can be compared across all ten years went from 13.6% to 12.2%.
- Under six ways of counting, including combining overlapping labels and leaving out anxiety, ADHD or autism in turn, the share with two or more rose by 2.3 to 3.5 points every time.
- The share of children whose health usually or always limits what they can do did not clearly change.
- The overall figure was close to flat before 2022 and rose between the 2021 and 2022 surveys. With a separate jump allowed for 2022, the overall trend is no longer clear, at 0.14 points a year (-0.13 to 0.41). The trends for two or more conditions, at 0.29 points a year (0.07 to 0.50), and for developmental and mental health conditions, at 0.38 (0.16 to 0.60), remain.

## Data

| Layer | Source | Notes |
|---|---|---|
| Child health, 2016 to 2025 | National Survey of Children's Health public use files, US Census Bureau for HRSA | Parent report, ages 3 to 17 |
| Comparison survey, 2019-2020 to 2024-2025 | NHIS Child Summary Health Statistics, CDC, data.cdc.gov dataset wxz7-ekz9 | A separate survey, used to check direction and size |

`scripts/fetch.py` downloads both into `data/raw`. No API keys are needed. The survey files are not stored in this repository.

Source: Health Resources and Services Administration, Maternal and Child Health Bureau. National Survey of Children's Health Public Use Microdata Files, 2016 to 2025. Administered by the U.S. Census Bureau. Retrieved December 8, 2026 from https://www.census.gov/programs-surveys/nsch/data/datasets.html. The comparison file is a US government work from the National Center for Health Statistics.

The Census Bureau asks users of the files to use them for statistical reporting and analysis only, to make no use of the identity of any person discovered, and not to link them with individually identifiable data from any other source. This study reports weighted group estimates and links nothing at the child level.

## Method

- **Conditions.** Physical: asthma, frequent or severe headaches, heart condition, epilepsy, blood disorder, cerebral palsy, cystic fibrosis and Down syndrome. Developmental and mental health: anxiety, depression, behavior or conduct problems, ADHD, autism, developmental delay, learning disability, speech or language disorder, intellectual disability and Tourette syndrome.
- **Left out.** Allergies, diabetes, arthritis, a genetic condition, substance use, brain injury, fetal alcohol, hearing and vision difficulty, and obesity, because the question changed or was not asked in every year.
- **A child with a condition.** Yes on any item counts as yes. No on every item, with at most two unanswered, counts as no. Anyone else is left out of that measure.
- **Estimates.** Survey weights with Taylor linearized standard errors, strata by state and sampling stratum. Change is the average of 2024 and 2025 minus the average of 2016 and 2017.
- **A rise.** The 95% interval of the change excludes zero and the trend has a Benjamini-Hochberg q below 0.05 in the same direction.
- **Checks.** The CDC's published figures for ten developmental and mental health conditions from 2016 to 2021 agree with these within 0.5 points in 66 comparisons, with mine usually a little lower. The rebuilt code matches 300 yearly figures and 30 of 30 verdicts, and 345 figures on the page.

## Limitations

- The figures are parents' reports of what a doctor or other provider told them, so they combine how many children have a condition with how many have had it identified.
- Different children are sampled each year, so the survey describes conditions occurring together and cannot show one leading to another.
- I cannot tell from this survey how much of the step between 2021 and 2022 reflects children and how much reflects how parents answered.
- A child with a condition that is not on the list, such as an allergy or diabetes, and one that is, is counted as having one.
- A small gap with the CDC and Lebrun-Harris figures is unexplained. A later reweighted release is a likely reason, which I could not confirm. The definition in Forrest and others (JAMA 2025) could not be read, so I did not compare with it.
- Cerebral palsy meets the rule for a fall, but the trend depends on 2025, when its unanswered items were highest, and I treat it as unreliable.
- Nothing here identifies a cause, and none of it is medical advice.

## Run it

```
pip install -r requirements.txt
python3 scripts/fetch.py
python3 scripts/study.py
python3 scripts/multiple.py
python3 scripts/page_data.py
jupyter lab notebooks/chronic_illness_rise.ipynb
npm install
npm run dev
```

`npm run build` writes the page to `dist/`, and a GitHub Actions workflow publishes it to GitHub Pages.

## License

The code is under the MIT License (`LICENSE`). The text, charts and figures are under CC BY 4.0 (`LICENSE-TEXT.md`). The page uses the Geist and Geist Mono fonts from the Geist Project, under the SIL Open Font License 1.1, which allows them to be bundled and redistributed.
