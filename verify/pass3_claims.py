"""Pass 3: recompute every figure written in the study and confirm the sentence carries it."""
import json
import re
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
read = lambda name: pd.read_csv(ROOT / "data" / name)
verdicts, yearly = read("verdicts.csv").set_index("measure"), read("yearly.csv").set_index(["measure", "year"])
step, loo = read("verify/pass3_step_2022.csv").set_index("measure"), read("verify/pass3_leave_one_out.csv")
choices = read("verify/pass3_choices.csv").set_index(["choice", "measure"])
published, nhis = read("verify/pass2_published.csv"), read("verify/pass2_nhis.csv").set_index("indicator")
contrast = read("verify/pass3_group_contrasts.csv").set_index(["measure", "contrast"])

notebook = json.loads((ROOT / "notebooks" / "chronic_illness_rise.ipynb").read_text())
text = "\n".join("".join(c["source"]) for c in notebook["cells"] if c["cell_type"] == "markdown")
text += "\n" + (ROOT / "README.md").read_text()


def n(value, places=1):
    return str(Decimal(repr(float(value))).quantize(Decimal(1).scaleb(-places), ROUND_HALF_UP))


def first(cell):
    return float(str(cell).split()[0])


A, M, P = "Any chronic condition", "Any developmental or mental health condition", "Any physical condition"
v = lambda m, c: verdicts.loc[m, c]
fromto = lambda m: f"from {n(v(m, 'start'))}% to {n(v(m, 'end'))}%"
two = lambda m, years: (yearly.loc[(m, years[0]), "percent"] + yearly.loc[(m, years[1]), "percent"]) / 2
asthma_out = loo[(loo.measure == P) & (loo.left_out == "Asthma")].change.iloc[0]
overall_loo = loo[loo.measure == A].change
leeb = published[(published.source == "Leeb 2024 (CDC)") & (published.measure == "ever any")].set_index("years")
asthma_n, adhd_n = nhis.loc["Current asthma"], nhis.loc["Ever having attention-deficit/hyperactivity disorder"]
learn_n = nhis.loc["Ever having a learning disability"]

claims = [
    f"and {n(leeb.loc['2021', 'published'])}% in 2021",
    f"from {n(v(A, 'start'))}% in 2016 and 2017 to {n(v(A, 'end'))}% in 2024 and 2025",
    f"about {n(v(A, 'start_millions'))} million children at the start and {n(v(A, 'end_millions'))} million at the end",
    f"which went {fromto(M)}", f"went {fromto(P)}",
    f"Anxiety went {fromto('Anxiety')}", f"ADHD {fromto('ADHD')}", f"autism {fromto('Autism')}",
    f"learning disability {fromto('Learning disability')}", f"speech or language disorder {fromto('Speech or language disorder')}",
    f"asthma went {fromto('Asthma')}", f"headaches {fromto('Frequent or severe headaches')}",
    f"overall figure rose {n(yearly.loc[(A, 2022), 'percent'] - yearly.loc[(A, 2021), 'percent'])} points",
    f"moved only {n(first(step.loc[A, '2016-17 to 2020-21']))} points",
    f"rose another {n(first(step.loc[A, '2022-23 to 2024-25']))} point",
    f"jump is estimated at {n(first(step.loc[A, 'step']))} points",
    f"remaining slope at {n(first(step.loc[A, 'slope_with_step']), 2)} points a year",
    f"slope stays at {n(first(step.loc[M, 'slope_with_step']), 2)} points a year",
    f"rose {n(first(step.loc[M, '2016-17 to 2020-21']))} points from 2016-2017 to 2020-2021",
    f"physical conditions fell {n(-first(step.loc[P, '2016-17 to 2020-21']))} points",
    f"a little larger, at {n(choices.loc[('held to the 2016-2017 mix of children', A), 'change'])} points",
    f"stays between {n(overall_loo.min())} and {n(overall_loo.max())} points",
    f"fall shrinks to {n(-asthma_out)} points",
    f"reported {n(leeb.loc['2016', 'published'])}% in 2016",
    f"gives {n(leeb.loc['2016', 'ours'])}% and {n(leeb.loc['2021', 'ours'])}%",
    f"a rise of the same {n(leeb.loc['2021', 'ours'] - leeb.loc['2016', 'ours'])} points",
    f"asthma figure for children was {n(asthma_n.early)}% at both ends",
    f"ADHD went from {n(adhd_n.early)}% to {n(adhd_n.late)}%",
    f"learning disability from {n(learn_n.early)}% to {n(learn_n.late)}%",
    f"asthma at {n(two('Asthma', (2019, 2020)))}% and {n(two('Asthma', (2024, 2025)))}%",
    f"current ADHD going from {n(two('ADHD', (2019, 2020)))}% to {n(two('ADHD', (2024, 2025)))}%",
    f"current learning disability from {n(two('Learning disability', (2019, 2020)))}% to {n(two('Learning disability', (2024, 2025)))}%",
]

T = "Two or more conditions"
one_start, one_end = v(A, "start") - v(T, "start"), v(A, "end") - v(T, "end")
claims += [f"whose share went {fromto(T)}", f"exactly one went from {n(one_start)}% to {n(one_end)}%"]

failed = [c for c in claims if c not in text]

# Claims made in words.
words = {
    "limitation did not clearly change": v("Limited by health", "verdict") == "No clear change",
    "every named riser has the verdict Rose": all(v(m, "verdict") == "Rose" for m in
        ["Anxiety", "ADHD", "Autism", "Learning disability", "Speech or language disorder", A, M]),
    "asthma, headaches, cerebral palsy and physical have the verdict Fell": all(v(m, "verdict") == "Fell" for m in
        ["Asthma", "Frequent or severe headaches", "Cerebral palsy", P]),
    "overall, both groups: same verdict under every choice": all(
        set(choices.xs(m, level="measure").verdict) == {v(m, "verdict")} for m in (A, M, P)),
    "slope with step cannot be told from zero (overall)": "(-" in step.loc[A, "slope_with_step"],
    "slope with step stays above zero (developmental)": "(+" in step.loc[M, "slope_with_step"],
    "higher income rose more": contrast.loc[(A, "400% or more minus Under 100% FPL"), "q"] < 0.05,
    "White rose more than Black": contrast.loc[(A, "White minus Black"), "q"] < 0.05,
    "girls against boys not clear": contrast.loc[(A, "Girls minus Boys"), "q"] >= 0.05,
    "all leave-one-out overall rises stay above zero": bool((loo[loo.measure == A].low > 0).all()),
}
failed += [k for k, ok in words.items() if not ok]

# Style: no contractions, no em dashes, no bold.
for label, pattern in (("contraction", r"\b\w+(n't|'re|'ve|'ll)\b"), ("em dash", "—"), ("bold", r"\*\*")):
    if re.search(pattern, text):
        failed.append(label)

print(f"figures checked: {len(claims)}, statements checked: {len(words)}, failed: {len(failed)}")
for item in failed:
    print("  FAILED:", item)
