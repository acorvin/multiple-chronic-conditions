"""Pass 3: rerun the headline measures under other choices, and test the 2022 step."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import study as s

VERIFY = s.OUT / "verify"
frames = s.load()
base = pd.read_csv(s.OUT / "yearly.csv")


def run(label, group, measures=s.HEADLINE, drop=()):
    table = s.yearly(group, measures)
    if drop:
        table = table[~table.year.isin(drop)]
    out = s.verdicts(table, measures, drop)
    return out[["measure", "change", "low", "high", "verdict"]].assign(choice=label)


def rebuilt(max_missing):
    out = {}
    for year, f in frames.items():
        new = s.combined(f, max_missing)
        out[year] = f.assign(**{c: new[c] for c in new})
    return out


combos = [s.ANY, s.ANY_PHYSICAL, s.ANY_MIND, s.TWO]
runs = [run("as written", frames),
        run("only children who answered every item", rebuilt(0), combos),
        run("every unanswered item counted as no", rebuilt(None), combos),
        run("2020 and 2021 left out of the trend", frames, drop=(2020, 2021)),
        run("held to the 2016-2017 mix of children", s.standardized(frames))]
choices = pd.concat(runs)
choices.to_csv(VERIFY / "pass3_choices.csv", index=False)
print(choices.pivot(index="measure", columns="choice", values="change").round(2).T.to_string())
print(choices.pivot(index="measure", columns="choice", values="verdict").T.to_string())

# Leave out one condition at a time.
loo = []
for combo, names in ((s.ANY, list(s.CONDITIONS)), (s.ANY_PHYSICAL, list(s.PHYSICAL)), (s.ANY_MIND, list(s.MIND))):
    for left in names:
        group = {y: f.assign(x=s.any_of(f, [n for n in names if n != left], 2)) for y, f in frames.items()}
        c = s.change(group, "x")
        loo.append({"measure": combo, "left_out": left, "change": c["change"], "low": c["low"], "high": c["high"]})
loo = pd.DataFrame(loo)
loo.to_csv(VERIFY / "pass3_leave_one_out.csv", index=False)
print("\nleave one condition out:")
print(loo.groupby("measure").agg(smallest=("change", "min"), largest=("change", "max"), low=("low", "min"), high=("high", "max")).round(2))

# The 2022 step: change inside each stretch, and a line with a separate jump at 2022.
rows = []
for measure in s.HEADLINE:
    t = base[base.measure == measure].sort_values("year")
    y, se, year = t.percent.to_numpy(), t.se.to_numpy(), t.year.to_numpy()
    out = {"measure": measure}
    for label, a, b in (("2016-17 to 2020-21", (2016, 2017), (2020, 2021)), ("2022-23 to 2024-25", (2022, 2023), (2024, 2025)),
                        ("2021 to 2022", (2021,), (2022,))):
        first, first_se, _ = s.two_year(base, measure, a)
        last, last_se, _ = s.two_year(base, measure, b)
        half = 1.96 * np.hypot(first_se, last_se)
        out[label] = f"{last - first:+.2f} ({last - first - half:+.2f} to {last - first + half:+.2f})"
    X = np.column_stack([np.ones(10), year - 2022, (year >= 2022).astype(float)])
    W = np.diag(1 / se ** 2)
    cov = np.linalg.inv(X.T @ W @ X)
    beta = cov @ X.T @ W @ y
    resid = y - X @ beta
    cov *= max(1.0, resid @ W @ resid / 7)
    for i, name in ((1, "slope_with_step"), (2, "step")):
        half = stats.t.ppf(0.975, 7) * np.sqrt(cov[i, i])
        out[name] = f"{beta[i]:+.2f} ({beta[i] - half:+.2f} to {beta[i] + half:+.2f})"
    rows.append(out)
step = pd.DataFrame(rows)
step.to_csv(VERIFY / "pass3_step_2022.csv", index=False)
print("\n2022 step:")
print(step.to_string(index=False))

# Cerebral palsy: how much does the fall rest on 2025, and on unanswered items?
cp = base[base.measure == "Cerebral palsy"][["year", "percent", "se", "cases", "n"]].copy()
cp["unanswered"] = [100 * f["Cerebral palsy"].isna().mean() for f in frames.values()]
print("\ncerebral palsy:")
print(cp.round(3).to_string(index=False))
for drop in ((), (2025,)):
    slope, _, p = s.trend(base, "Cerebral palsy", drop)
    print("trend without", drop, round(slope, 4), round(p, 4))
a = s.two_year(base, "Cerebral palsy", (2016, 2017))
b = s.two_year(base, "Cerebral palsy", (2023, 2024))
print("2016-17 to 2023-24:", round(b[0] - a[0], 3), "+/-", round(1.96 * np.hypot(a[1], b[1]), 3))

# Do the changes differ between groups? Benjamini-Hochberg across the contrasts.
from statsmodels.stats.multitest import multipletests
g = pd.read_csv(s.OUT / "groups.csv")
contrasts = [("sex", "Girls", "Boys"), ("race_ethnicity", "White", "Black"), ("race_ethnicity", "White", "Hispanic"),
             ("income", "400% or more", "Under 100% FPL"), ("age_group", "12-17", "3-5")]
rows = []
for measure in (s.ANY, s.SHCN):
    part = g[g.measure == measure].set_index(["split", "group"])
    for split, a, b in contrasts:
        x, z = part.loc[(split, a)], part.loc[(split, b)]
        diff, se = x.change - z.change, np.hypot(x.se, z.se)
        rows.append({"measure": measure, "contrast": f"{a} minus {b}", "difference": diff, "low": diff - 1.96 * se,
                     "high": diff + 1.96 * se, "p": 2 * stats.norm.sf(abs(diff / se))})
contrast = pd.DataFrame(rows)
contrast["q"] = multipletests(contrast.p, method="fdr_bh")[1]
contrast.to_csv(VERIFY / "pass3_group_contrasts.csv", index=False)
print("\ngroup contrasts:")
print(contrast.round(3).to_string(index=False))
