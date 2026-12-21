"""Pass 1b: rebuild the headline figures from the raw files without importing the study code.

Written from docs/rules.md. Variance comes from a stratified rescaled bootstrap (Rao and Wu),
where the study uses Taylor linearization.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
YEARS = list(range(2016, 2026))
REPS = 600
CURRENT = {"physical": ["k2q40", "headache", "heart", "k2q42"],
           "mind": ["k2q33", "k2q32", "k2q34", "k2q31", "k2q35", "k2q36", "k2q30", "k2q37", "k2q60", "k2q38"]}
EVER = ["blood", "k2q61a", "cystfib", "downsyn"]
NAMES = {"k2q40": "Asthma", "headache": "Frequent or severe headaches", "heart": "Heart condition",
         "k2q42": "Epilepsy", "blood": "Blood disorder", "k2q61a": "Cerebral palsy", "cystfib": "Cystic fibrosis",
         "downsyn": "Down syndrome", "k2q33": "Anxiety", "k2q32": "Depression", "k2q34": "Behavior or conduct problems",
         "k2q31": "ADHD", "k2q35": "Autism", "k2q36": "Developmental delay", "k2q30": "Learning disability",
         "k2q37": "Speech or language disorder", "k2q60": "Intellectual disability", "k2q38": "Tourette syndrome"}


def pair(stem):
    return (stem, stem + "_curr") if stem in ("headache", "heart") else (stem + "a", stem + "b")


def indicators(year):
    path = sorted((ROOT / "data" / "raw" / str(year)).glob("*topical_Stata/*.dta"))
    assert len(path) == 1, path
    d = pd.read_stata(path[0], convert_categoricals=False)
    d.columns = d.columns.str.lower()
    total_rows = len(d)
    d = d[(d.sc_age_years >= 3) & (d.sc_age_years <= 17)]
    cols = {}
    for stem in CURRENT["physical"] + CURRENT["mind"]:
        ever, now = pair(stem)
        e, n = d[ever].to_numpy(float), d[now].to_numpy(float)
        cols[NAMES[stem]] = np.where((e == 1) & (n == 1), 1.0, np.where((e == 2) | ((e == 1) & (n == 2)), 0.0, np.nan))
    for var in EVER:
        e = d[var].to_numpy(float)
        cols[NAMES[var]] = np.where(e == 1, 1.0, np.where(e == 2, 0.0, np.nan))
    physical = [NAMES[s] for s in CURRENT["physical"] + EVER]
    mind = [NAMES[s] for s in CURRENT["mind"]]

    def combine(names, need=1):
        block = np.column_stack([cols[x] for x in names])
        yes = np.nansum(block, axis=1) >= need
        gaps = np.isnan(block).sum(axis=1)
        return np.where(yes, 1.0, np.where(gaps <= 2, 0.0, np.nan))

    cols["Any chronic condition"] = combine(physical + mind)
    cols["Any physical condition"] = combine(physical)
    cols["Any developmental or mental health condition"] = combine(mind)
    known = ~np.isnan(cols["Any chronic condition"])
    count = np.nansum(np.column_stack([cols[x] for x in physical + mind]), axis=1)
    cols["Two or more conditions"] = np.where(known, (count >= 2).astype(float), np.nan)
    s = d.sc_cshcn.to_numpy(float)
    cols["Special health care need"] = np.where(s == 1, 1.0, np.where(s == 2, 0.0, np.nan))
    h = d.hcability.to_numpy(float)
    cols["Limited by health"] = np.where(np.isin(h, [4, 5]), 1.0, np.where(np.isin(h, [1, 2, 3]), 0.0, np.nan))
    bmi = d.bmiclass.to_numpy(float)
    older = d.sc_age_years.to_numpy(float) >= 10
    cols["Obesity (ages 10-17)"] = np.where(older & (bmi == 4), 1.0, np.where(older & np.isin(bmi, [1, 2, 3]), 0.0, np.nan))
    for label, var in [("Needs prescription medicine", "sc_k2q12"), ("Uses more services than most", "sc_k2q15"),
                       ("Limited in ability to do things", "sc_k2q18"), ("Needs special therapy", "sc_k2q21"),
                       ("Needs counseling or treatment", "sc_k2q23")]:
        cols[label] = np.where(np.isnan(s), np.nan, (d[var].to_numpy(float) == 1).astype(float))
    stratum = d.fipsst.astype(str) + "/" + d.stratum.astype(str).str.upper().str.replace("2A", "2")
    return pd.DataFrame(cols), d.fwc.to_numpy(float), pd.factorize(stratum)[0], total_rows


def replicate_weights(w, strata, rng):
    out = np.zeros((len(w), REPS), dtype=np.float32)
    for h in range(strata.max() + 1):
        rows = np.flatnonzero(strata == h)
        m = len(rows)
        if m < 2:
            out[rows] = w[rows, None]
            continue
        draws = rng.multinomial(m - 1, np.full(m, 1 / m), size=REPS).T
        out[rows] = w[rows, None] * draws * (m / (m - 1))
    return out


rng = np.random.default_rng(20261208)
records, sizes = [], {}
for year in YEARS:
    cols, w, strata, sizes[year] = indicators(year)
    rep = replicate_weights(w, strata, rng)
    for name in cols:
        y = cols[name].to_numpy(float)
        ok = ~np.isnan(y)
        num, den = (w[ok] * y[ok]).sum(), w[ok].sum()
        boot = (y[ok].astype(np.float32) @ rep[ok]) / rep[ok].sum(axis=0)
        records.append({"measure": name, "year": year, "percent": 100 * num / den, "se": 100 * boot.std(ddof=1),
                        "n": int(ok.sum()), "cases": int(y[ok].sum()), "millions": num / den * w.sum() / 1e6})
table = pd.DataFrame(records)

summary = []
for name, g in table.groupby("measure", sort=False):
    g = g.set_index("year")
    start, end = g.loc[[2016, 2017]], g.loc[[2024, 2025]]
    change = end.percent.mean() - start.percent.mean()
    half = 1.96 * np.sqrt((start.se ** 2).sum() / 4 + (end.se ** 2).sum() / 4)
    X = np.column_stack([np.ones(10), np.array(YEARS) - 2020.5])
    W = np.diag(1 / g.loc[YEARS].se.to_numpy() ** 2)
    y = g.loc[YEARS].percent.to_numpy()
    cov = np.linalg.inv(X.T @ W @ X)
    beta = cov @ X.T @ W @ y
    resid = y - X @ beta
    scale = max(1.0, resid @ W @ resid / 8)
    se = np.sqrt(scale * cov[1, 1])
    summary.append({"measure": name, "start": start.percent.mean(), "end": end.percent.mean(), "change": change,
                    "low": change - half, "high": change + half, "slope": beta[1],
                    "p": 2 * stats.t.sf(abs(beta[1] / se), 8),
                    "start_millions": start.millions.mean(), "end_millions": end.millions.mean()})
summary = pd.DataFrame(summary)


def benjamini_hochberg(p):
    order = np.argsort(p)
    ranked = p[order] * len(p) / np.arange(1, len(p) + 1)
    q = np.empty(len(p))
    q[order] = np.minimum.accumulate(ranked[::-1])[::-1].clip(max=1)
    return q


# One correction across every measure and condition, as docs/rules.md sets out.
summary["q"] = benjamini_hochberg(summary.p.to_numpy())
summary["verdict"] = np.where((summary.q < .05) & (summary.low > 0) & (summary.slope > 0), "Rose",
                              np.where((summary.q < .05) & (summary.high < 0) & (summary.slope < 0), "Fell",
                                       "No clear change"))
table.to_csv(ROOT / "data" / "verify" / "pass1_yearly.csv", index=False)
summary.to_csv(ROOT / "data" / "verify" / "pass1_summary.csv", index=False)

theirs = pd.read_csv(ROOT / "data" / "yearly.csv")
both = table.merge(theirs, on=["measure", "year"], suffixes=("_check", "_study"))
print("rows in each full file:", sizes)
print("yearly cells compared:", len(both), "of", len(table))
print("largest percent gap (points):", (both.percent_check - both.percent_study).abs().max())
print("n and case counts identical:", bool((both.n_check == both.n_study).all() and (both.cases_check == both.cases_study).all()))
ratio = both.se_check / both.se_study
print("standard error ratio bootstrap/linearized: median %.3f, 5th %.3f, 95th %.3f, min %.2f, max %.2f"
      % (ratio.median(), ratio.quantile(.05), ratio.quantile(.95), ratio.min(), ratio.max()))
v = pd.read_csv(ROOT / "data" / "verdicts.csv")
m = summary.merge(v, on="measure", suffixes=("_check", "_study"))
print("measures compared:", len(m), "of", len(summary), "| verdicts file rows:", len(v))
print("largest change gap:", (m.change_check - m.change_study).abs().max())
print("verdicts identical:", int((m.verdict_check == m.verdict_study).sum()), "of", len(m))
print("largest q ratio:", (m.q_check / m.q_study).max(), "smallest:", (m.q_check / m.q_study).min())
print(m[m.verdict_check != m.verdict_study][["measure", "change_check", "change_study", "q_check", "q_study", "verdict_check", "verdict_study"]].round(4).to_string(index=False))
