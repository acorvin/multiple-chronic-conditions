# Definitions and decision rules

Written 2026-12-08, before any figure in this study was computed. An earlier study in
`../child-chronic-illness` had already shown trends for 13 conditions and for the special
health care needs screener, so the analyst was not blind to those. A dated local record,
not a public pre-registration.

## Question

Are more US children living with a chronic illness than before?

## Data

National Survey of Children's Health (NSCH), 2016 to 2025, ages 3 to 17, parent report.
Question wording was read in the English questionnaire for ages 12 to 17 for each of the
ten years.

## Conditions counted

Only questions asked in the same words in all ten years.

- **Physical (8):** asthma, frequent or severe headaches, heart condition, epilepsy
  (each: has it now); blood disorder, cerebral palsy, cystic fibrosis, Down syndrome
  (each: ever told, because "now" was not asked in every year and these are lifelong).
- **Developmental and mental health (10):** anxiety, depression, behavior or conduct
  problems, ADHD, autism, developmental delay, learning disability, speech or language
  disorder, intellectual disability, Tourette syndrome (each: has it now).

## Left out of the main measures, and why

| Condition | Reason |
|---|---|
| Allergies | "seasonal" added to the question in 2022 |
| Diabetes | type 2 only from 2022 |
| Arthritis | replaced by an autoimmune disease question in 2022 |
| Genetic condition | no longer asked from 2023 |
| Substance use, brain injury, fetal alcohol | not asked in all years |
| Hearing and vision difficulty | impairments, asked differently from the illnesses |
| Obesity | shown separately; from reported height and weight, ages 10 to 17 |

Allergies and diabetes are examined as a sensitivity check inside 2016-2021 and inside
2022-2025, never across the break.

## Measures

1. Any chronic condition (any of the 18)
2. Any chronic physical condition (8)
3. Any developmental or mental health condition (10)
4. Special health care need (the five-part screener, which requires a condition lasting
   12 months or more and does not depend on the list above)
5. Limited by health: parent says health conditions usually or always affect the child's
   ability to do things other children the same age do
6. Two or more of the 18 conditions

A child counts as yes on measures 1 to 3 if any item is yes, and as no if no item is yes
and at most two items are unanswered. Otherwise the child is left out of that measure.

## Estimates

Survey weighted, Taylor linearized standard errors, strata state by sampling stratum.
Change is the average of 2024 and 2025 minus the average of 2016 and 2017. Trend is a
precision weighted straight line through the ten yearly estimates. Benjamini and Hochberg
correction across all measures and conditions tested.

## Verdicts

- **Rose** or **fell:** the 95% interval of the change excludes zero **and** the trend has
  q below 0.05 in the same direction.
- **No clear change:** anything else.
- "Chronic illness rose" may be written only for the measure that passes. The physical,
  developmental and mental health measures are always reported side by side with the total,
  so a rise in one is never presented as a rise in all.

## What cannot be shown

No cause. No separation of more illness from more diagnosis (the earlier study addresses
that for developmental and mental health conditions only).

## Three verification passes

1. Rebuild every headline figure from the raw files with separately written code and a
   different variance method, and match raw row counts and answer counts.
2. Compare with figures published by others, from other surveys where possible.
3. Check every number and claim in the write-up against the result files, and rerun under
   other reasonable choices (missing answers, pandemic years, population mix, leaving out
   each condition).
