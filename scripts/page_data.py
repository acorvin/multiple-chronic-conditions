"""Write src/lib/data.json for the page from the result files. Run study.py and multiple.py first."""
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
read = lambda name: pd.read_csv(ROOT / "data" / name)
verdicts = read("verdicts.csv").set_index("measure")
yearly = read("multiple_yearly.csv")
by_condition = read("multiple_by_condition.csv")
pairs = read("multiple_pairs.csv")
sens = read("multiple_sensitivity.csv")
step = read("verify/pass3_step_2022.csv").set_index("measure")

ANY, TWO, ONE = "Any chronic condition", "Two or more conditions", "Exactly one condition"
MIN_REPORTS = 100  # below this, in either period, no figure is shown


def span(row):
    return {k: round(float(row[k]), 3) for k in ("start", "end", "change", "low", "high")}


def parse(text):
    value, rest = text.split(" (")
    low, high = rest.rstrip(")").split(" to ")
    return {"value": float(value), "low": float(low), "high": float(high)}


series = []
for measure, key in ((ONE, "one"), (TWO, "two")):
    t = yearly[yearly.measure == measure]
    series.append({"key": key, "points": [{"year": int(r.year), "percent": round(r.percent, 3), "low": round(r.low, 3),
                                           "high": round(r.high, 3)} for r in t.itertuples()]})

conditions = []
for r in by_condition.itertuples():
    enough = min(r.n_then, r.n_now) >= MIN_REPORTS
    mine = pairs[pairs.condition == r.condition]
    conditions.append({"name": r.condition, "enough": bool(enough), "reports": int(r.n_now),
                       "start": round(r.start, 3), "end": round(r.end, 3), "change": round(r.change, 3),
                       "low": round(r.low, 3), "high": round(r.high, 3), "clear": bool(r.q < 0.05),
                       "with": {p.other: {"percent": round(p.percent, 2), "half": round(1.96 * p.se, 2)}
                                for p in mine.itertuples()} if enough else {}})

definitions = []
for label, g in sens.groupby("definition", sort=False):
    g = g.set_index("measure")
    definitions.append({"label": label, "one": span(g.loc[ONE]), "two": span(g.loc[TWO])})

total = lambda m: {k: round(float(verdicts.loc[m, k]), 3) for k in ("start", "end", "start_millions", "end_millions")}
data = {
    "physical": ["Asthma", "Frequent or severe headaches", "Heart condition", "Epilepsy", "Blood disorder",
                 "Cerebral palsy", "Cystic fibrosis", "Down syndrome"],
    "any": total(ANY), "two": total(TWO), "one": definitions[0]["one"], "twoChange": definitions[0]["two"],
    "series": series, "conditions": conditions, "definitions": definitions,
    "before2022": parse(step.loc[TWO, "2016-17 to 2020-21"]), "slopeWithStep": parse(step.loc[TWO, "slope_with_step"]),
}
(ROOT / "src" / "lib" / "data.json").write_text(json.dumps(data, separators=(",", ":")))
print("conditions without figures:", [c["name"] for c in conditions if not c["enough"]])
print("clear changes:", [c["name"] for c in conditions if c["clear"]])
