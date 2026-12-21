"""Data for the page samples. Run from the study folder; writes prototypes/data.js."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import study as s

names = list(s.CONDITIONS)
frames = s.load()
bits = 2 ** np.arange(len(names))

# One row per distinct combination of yes and unanswered, per year, so the page can apply
# the study's own rule to any list of conditions the reader chooses.
patterns = {}
for year, f in frames.items():
    block = f[names].to_numpy(float)
    key = pd.DataFrame({"yes": (block == 1) @ bits, "gap": np.isnan(block) @ bits, "w": f["fwc"].to_numpy(float)})
    g = key.groupby(["yes", "gap"]).w.sum().reset_index()
    patterns[year] = [[int(r.yes), int(r.gap), int(round(r.w))] for r in g.itertuples()]

# Among children with one condition, how many also have each of the others.
together = {}
for period, years in (("then", s.START), ("now", s.END)):
    pooled = pd.concat([frames[y] for y in years])
    for a in names:
        has = pooled[pooled[a] == 1]
        w = has.fwc.to_numpy(float)
        others = has[[b for b in names if b != a]]
        row = {"n": len(has), "any": 100 * w[(others == 1).any(axis=1).to_numpy()].sum() / w.sum(), "with": {}}
        for b in others:
            known = others[b].notna().to_numpy()
            row["with"][b] = round(100 * w[known & (others[b] == 1).to_numpy()].sum() / w[known].sum(), 1)
        row["any"] = round(row["any"], 1)
        together.setdefault(a, {})[period] = row

for f in frames.values():
    f["Exactly one"] = ((f[s.ANY] == 1) & (f[s.TWO] == 0)).astype(float).where(f[s.ANY].notna())
counts = s.yearly(frames, ["Exactly one", s.TWO])
counts = {m: [round(v, 2) for v in counts[counts.measure == m].percent] for m in ("Exactly one", s.TWO)}

# What the screener says a child needs, as shares and as numbers of children.
verdicts = pd.read_csv(s.OUT / "verdicts.csv").set_index("measure")
yearly = pd.read_csv(s.OUT / "yearly.csv")
asks = []
for name in list(s.SCREENER) + [s.SHCN]:
    t = yearly[yearly.measure == name].set_index("year")
    asks.append({"name": name, "verdict": verdicts.loc[name, "verdict"],
                 "then": round(t.loc[list(s.START)].percent.mean(), 2), "now": round(t.loc[list(s.END)].percent.mean(), 2),
                 "thenM": round(t.loc[list(s.START)].children_millions.mean(), 2),
                 "nowM": round(t.loc[list(s.END)].children_millions.mean(), 2)})

data = {"names": names, "physical": list(s.PHYSICAL), "years": list(s.YEARS), "patterns": patterns,
        "together": together, "counts": counts, "asks": asks}
out = Path(__file__).with_name("data.js")
out.write_text("const DATA = " + json.dumps(data, separators=(",", ":")) + ";\n")

# Check: the pattern table with every condition chosen must give the study's figures.
full = 2 ** len(names) - 1
worst = 0
for year, rows in patterns.items():
    yes = sum(w for y, g, w in rows if y & full)
    no = sum(w for y, g, w in rows if not y & full and bin(g & full).count("1") <= 2)
    study = yearly[(yearly.measure == s.ANY) & (yearly.year == year)].percent.iloc[0]
    worst = max(worst, abs(100 * yes / (yes + no) - study))
print("bytes", out.stat().st_size, "rows", sum(map(len, patterns.values())), "largest gap from study", worst)
for a in asks:
    print(a)
for a in ["Asthma", "Anxiety", "ADHD", "Autism"]:
    print(a, together[a]["then"]["any"], together[a]["now"]["any"], together[a]["now"]["n"])
