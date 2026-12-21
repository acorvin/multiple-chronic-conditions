"""Rebuild the page's figures from the raw files without the study or page code, and compare."""
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
page = json.loads((ROOT / "src" / "lib" / "data.json").read_text())
PAIRED = [("Asthma", "k2q40a", "k2q40b"), ("Frequent or severe headaches", "headache", "headache_curr"),
          ("Heart condition", "heart", "heart_curr"), ("Epilepsy", "k2q42a", "k2q42b"), ("Anxiety", "k2q33a", "k2q33b"),
          ("Depression", "k2q32a", "k2q32b"), ("Behavior or conduct problems", "k2q34a", "k2q34b"),
          ("ADHD", "k2q31a", "k2q31b"), ("Autism", "k2q35a", "k2q35b"), ("Developmental delay", "k2q36a", "k2q36b"),
          ("Learning disability", "k2q30a", "k2q30b"), ("Speech or language disorder", "k2q37a", "k2q37b"),
          ("Intellectual disability", "k2q60a", "k2q60b"), ("Tourette syndrome", "k2q38a", "k2q38b")]
EVER = [("Blood disorder", "blood"), ("Cerebral palsy", "k2q61a"), ("Cystic fibrosis", "cystfib"), ("Down syndrome", "downsyn")]

years = {}
for year in range(2016, 2026):
    path, = (ROOT / "data" / "raw" / str(year)).glob("*topical_Stata/*.dta")
    d = pd.read_stata(path, convert_categoricals=False)
    d.columns = d.columns.str.lower()
    d = d[d.sc_age_years.between(3, 17)]
    names, cols = [], []
    for name, ever, now in PAIRED:
        e, c = d[ever].to_numpy(float), d[now].to_numpy(float)
        names.append(name)
        cols.append(np.where((e == 1) & (c == 1), 1.0, np.where((e == 2) | ((e == 1) & (c == 2)), 0.0, np.nan)))
    for name, ever in EVER:
        e = d[ever].to_numpy(float)
        names.append(name)
        cols.append(np.where(e == 1, 1.0, np.where(e == 2, 0.0, np.nan)))
    years[year] = (names, np.column_stack(cols), d.fwc.to_numpy(float))

gaps = {"yearly": [], "any other": [], "pairs": []}
for series in page["series"]:
    for point in series["points"]:
        _, m, w = years[point["year"]]
        count, missing = np.nansum(m, axis=1), np.isnan(m).sum(axis=1)
        known = (count > 0) | (missing <= 2)
        hit = count == 1 if series["key"] == "one" else count >= 2
        gaps["yearly"].append(abs(100 * w[known & hit].sum() / w[known].sum() - point["percent"]))

for condition in page["conditions"]:
    for key, pair in (("start", (2016, 2017)), ("end", (2024, 2025))):
        values = []
        for year in pair:
            names, m, w = years[year]
            i = names.index(condition["name"])
            has = m[:, i] == 1
            rest = np.delete(m, i, axis=1)
            yes = np.nansum(rest, axis=1) > 0
            known = has & (yes | (np.isnan(rest).sum(axis=1) <= 2))
            values.append(100 * w[known & yes].sum() / w[known].sum())
        gaps["any other"].append(abs(np.mean(values) - condition[key]))
    for other, stated in condition["with"].items():
        values = []
        for year in (2024, 2025):
            names, m, w = years[year]
            has, b = m[:, names.index(condition["name"])] == 1, m[:, names.index(other)]
            known = has & ~np.isnan(b)
            values.append(100 * (w[known] * b[known]).sum() / w[known].sum())
        gaps["pairs"].append(abs(np.mean(values) - stated["percent"]))

for name, values in gaps.items():
    print(f"{name}: {len(values)} figures, largest gap {max(values):.4f} points")
assert max(gaps["yearly"]) < 0.001 and max(gaps["any other"]) < 0.001 and max(gaps["pairs"]) < 0.006
print("all page figures reproduced")
