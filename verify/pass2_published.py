"""Pass 2: our files against figures other people published, using their definitions."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import study as s

rows = []


def add(source, measure, years, published, ours, note=""):
    rows.append({"source": source, "measure": measure, "years": years, "published": published,
                 "ours": round(ours, 2), "gap": round(ours - published, 2), "note": note})


def percent(frames, years, column, domain=None):
    return 100 * np.mean([s.estimate(frames[y], column, None if domain is None else domain(frames[y]))[0] for y in years])


def ever(frame, names, max_missing):
    block = pd.DataFrame({n: frame[s.MIND[n][0]].map({1: 1.0, 2: 0.0}) for n in names})
    return s.any_of(block, list(names), max_missing)


frames = s.load()
young = s.load(ages=(2, 8))
everyone = s.load(ages=(0, 17))
for group in (frames, young):
    for f in group.values():
        f["ever any"] = ever(f, s.MIND, 3)
        for name in s.MIND:
            f["ever " + name] = ever(f, [name], 0)

# Leeb et al, Prev Chronic Dis 2024;21:240142. Ages 3-17, ever diagnosed, out if more than 3 items missing.
# 2016 and 2021 totals read in the page text; the other years come from an extracted copy of Table 1.
leeb = {"ever any": [25.3, 25.5, 26.4, 26.1, 27.0, 27.7],
        "ever Anxiety": [8.4, 8.5, 9.7, 11.0, 10.7, 11.1], "ever Depression": [4.2, 3.8, 4.8, 5.0, 4.9, 5.4],
        "ever ADHD": [9.9, 9.7, 9.9, 9.6, 10.2, 10.6], "ever Behavior or conduct problems": [9.4, 8.9, 8.7, 8.6, 9.8, 8.9],
        "ever Autism": [2.8, 3.3, 2.9, 3.3, 3.0, 3.4], "ever Developmental delay": [6.5, 7.2, 7.0, 7.2, 7.6, 7.4],
        "ever Speech or language disorder": [8.2, 8.5, 8.7, 8.8, 8.9, 9.7],
        "ever Learning disability": [7.3, 7.8, 7.6, 7.3, 8.2, 8.5],
        "ever Intellectual disability": [1.1, 1.4, 1.2, 1.0, 1.5, 1.3], "ever Tourette syndrome": [0.3, 0.2, 0.2, 0.4, 0.2, 0.3]}
for column, values in leeb.items():
    for year, value in zip(range(2016, 2022), values):
        add("Leeb 2024 (CDC)", column, str(year), value, percent(frames, [year], column))

# CDC "Data and Statistics on Children's Mental Health", current diagnosis, NSCH 2023-2024, ages 3-17.
for name, value in [("Anxiety", 11), ("Depression", 4), ("Behavior or conduct problems", 8)]:
    add("CDC web page", name, "2023-2024", value, percent(frames, [2023, 2024], name), "published as a whole number")

# Meng and Wiznitzer, Prev Chronic Dis 2024;21:240126. Ages 2-8, NSCH 2021-2022.
for f in young.values():
    f["current any"] = s.any_of(f, list(s.MIND), 3)
add("Meng 2024", "ever any mental disorder, ages 2-8", "2021-2022", 19.0, percent(young, [2021, 2022], "ever any"))
add("Meng 2024", "current any mental disorder, ages 2-8", "2021-2022", 16.0, percent(young, [2021, 2022], "current any"))

# Lebrun-Harris et al, JAMA Pediatrics 2022 (figures as reported by a search of the article).
for name, year, value in [("Anxiety", 2016, 7.1), ("Anxiety", 2020, 9.2), ("Depression", 2016, 3.1), ("Depression", 2020, 4.0)]:
    add("Lebrun-Harris 2022", name, str(year), value, percent(frames, [year], name), "published before the 2024 data re-release")

# Census Bureau codebooks, weighted share with a special health care need, ages 0-17.
add("Census codebook", "Special health care need, ages 0-17", "2016", 100 * 13920366 / (13920366 + 59497593),
    percent(everyone, [2016], s.SHCN))
add("Census codebook", "Special health care need, ages 0-17", "2025", 100 * 15142140 / (15142140 + 57627896),
    percent(everyone, [2025], s.SHCN))
# MCHB data briefs, as reported by a search summary; the PDFs themselves refused automated reading.
for years, value in [((2017, 2018), 18.5), ((2019, 2020), 19.4), ((2022, 2023), 26.2)]:
    add("MCHB brief (unread)", "Special health care need, ages 0-17", f"{years[0]}-{years[1]}", value,
        percent(everyone, years, s.SHCN))

table = pd.DataFrame(rows)
table.to_csv(s.OUT / "verify" / "pass2_published.csv", index=False)
print(table.groupby("source").gap.agg(n="size", mean=lambda g: g.mean(), worst=lambda g: g.abs().max()).round(2))
print(table[(table.measure == "ever any") | (table.source != "Leeb 2024 (CDC)")].to_string(index=False))
print("Leeb condition rows off by more than 0.15:")
print(table[(table.source == "Leeb 2024 (CDC)") & (table.gap.abs() > 0.15)].to_string(index=False))


# NHIS child summary: a separate survey (CDC interviews), 2019-2025, ages 0-17 or as each indicator sets.
nhis = pd.read_csv(s.OUT / "nhis_child_summary.csv")
nhis = nhis[nhis.group == "Total"].copy()
# values above 100 are codes for "not asked that year"
nhis["percentage"] = pd.to_numeric(nhis.percentage, errors="coerce").where(lambda v: v <= 100)
bounds = nhis.confidence_interval.str.split(",", expand=True).astype(float)
nhis["se"] = (bounds[1] - bounds[0]) / 3.92
out = []
for name, g in nhis.dropna(subset=["percentage"]).groupby("outcome_or_indicator"):
    g = g.set_index("year").sort_index()
    early, late = [y for y in (2019, 2020) if y in g.index], [y for y in (2024, 2025) if y in g.index]
    if not early or not late:
        continue
    change = g.loc[late].percentage.mean() - g.loc[early].percentage.mean()
    se = np.sqrt((g.loc[early].se ** 2).sum() / len(early) ** 2 + (g.loc[late].se ** 2).sum() / len(late) ** 2)
    out.append({"indicator": name, "early_years": early, "late_years": late, "early": g.loc[early].percentage.mean(),
                "late": g.loc[late].percentage.mean(), "change": change, "low": change - 1.96 * se, "high": change + 1.96 * se})
second = pd.DataFrame(out)
second.to_csv(s.OUT / "verify" / "pass2_nhis.csv", index=False)
print("\nNHIS, 2019-2020 to 2024-2025:")
print(second.round(2).to_string(index=False))
print("\nNSCH over the same window, ages 3-17:")
for name in ["Asthma", "ADHD", "Learning disability", "Needs prescription medicine", s.ANY, s.SHCN]:
    a, a_se, _ = s.two_year(pd.read_csv(s.OUT / "yearly.csv"), name, (2019, 2020))
    b, b_se, _ = s.two_year(pd.read_csv(s.OUT / "yearly.csv"), name, (2024, 2025))
    half = 1.96 * np.hypot(a_se, b_se)
    print(f"{name:32s} {a:6.2f} {b:6.2f} {b - a:+.2f} ({b - a - half:+.2f} to {b - a + half:+.2f})")
