"""Are more US children living with a chronic illness? Rules are fixed in docs/rules.md."""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data"
YEARS = range(2016, 2026)
START, END = (2016, 2017), (2024, 2025)

# name: ("ever told" variable, "has it now" variable or None where only "ever" is used)
PHYSICAL = {
    "Asthma": ("k2q40a", "k2q40b"),
    "Frequent or severe headaches": ("headache", "headache_curr"),
    "Heart condition": ("heart", "heart_curr"),
    "Epilepsy": ("k2q42a", "k2q42b"),
    "Blood disorder": ("blood", None),
    "Cerebral palsy": ("k2q61a", None),
    "Cystic fibrosis": ("cystfib", None),
    "Down syndrome": ("downsyn", None),
}
MIND = {
    "Anxiety": ("k2q33a", "k2q33b"),
    "Depression": ("k2q32a", "k2q32b"),
    "Behavior or conduct problems": ("k2q34a", "k2q34b"),
    "ADHD": ("k2q31a", "k2q31b"),
    "Autism": ("k2q35a", "k2q35b"),
    "Developmental delay": ("k2q36a", "k2q36b"),
    "Learning disability": ("k2q30a", "k2q30b"),
    "Speech or language disorder": ("k2q37a", "k2q37b"),
    "Intellectual disability": ("k2q60a", "k2q60b"),
    "Tourette syndrome": ("k2q38a", "k2q38b"),
}
CONDITIONS = {**PHYSICAL, **MIND}
BROKEN = {"Allergies": ("allergies", "allergies_curr"), "Diabetes": ("k2q41a", "k2q41b"),
          "Diabetes type 2": ("diabetes", "diabetes_curr")}
ANY, ANY_PHYSICAL, ANY_MIND = "Any chronic condition", "Any physical condition", "Any developmental or mental health condition"
SHCN, LIMITED, TWO, OBESITY = "Special health care need", "Limited by health", "Two or more conditions", "Obesity (ages 10-17)"
HEADLINE = [ANY, ANY_PHYSICAL, ANY_MIND, SHCN, LIMITED, TWO]
ONLY_PHYSICAL, ONLY_MIND, BOTH = "Physical only", "Developmental or mental only", "Both kinds"
SCREENER = {"Needs prescription medicine": "sc_k2q12", "Uses more services than most": "sc_k2q15",
            "Limited in ability to do things": "sc_k2q18", "Needs special therapy": "sc_k2q21",
            "Needs counseling or treatment": "sc_k2q23"}
DESIGN = ["fipsst", "stratum", "hhid", "fwc"]
PEOPLE = ["sc_age_years", "sc_sex", "sc_race_r", "sc_hispanic_r", "fpl_i1", "currins"]
OTHER = ["sc_cshcn", "hcability", "bmiclass"]


def read(year: int, wanted: list[str]) -> pd.DataFrame:
    path = next((RAW / str(year)).glob("*topical_Stata/*.dta"))
    with pd.io.stata.StataReader(path) as reader:
        names = {n.lower(): n for n in reader.variable_labels()}
    frame = pd.read_stata(path, columns=[names[v] for v in wanted if v in names], convert_categoricals=False)
    frame.columns = frame.columns.str.lower()
    return frame.reindex(columns=wanted)


def status(frame: pd.DataFrame, ever: str, now: str | None) -> pd.Series:
    """1 = yes, 0 = no, NaN = not answered."""
    y = pd.Series(np.nan, index=frame.index)
    if now is None:
        y[frame[ever] == 2] = 0
        y[frame[ever] == 1] = 1
    else:
        y[(frame[ever] == 2) | ((frame[ever] == 1) & (frame[now] == 2))] = 0
        y[(frame[ever] == 1) & (frame[now] == 1)] = 1
    return y


def any_of(frame: pd.DataFrame, names: list[str], max_missing: int | None = 2) -> pd.Series:
    block = frame[names]
    yes = (block == 1).any(axis=1)
    y = pd.Series(np.nan, index=frame.index)
    allowed = len(names) if max_missing is None else max_missing
    y[~yes & (block.isna().sum(axis=1) <= allowed)] = 0
    y[yes] = 1
    return y


def combined(frame: pd.DataFrame, max_missing: int | None = 2) -> pd.DataFrame:
    out = {ANY: any_of(frame, list(CONDITIONS), max_missing),
           ANY_PHYSICAL: any_of(frame, list(PHYSICAL), max_missing),
           ANY_MIND: any_of(frame, list(MIND), max_missing)}
    count = (frame[list(CONDITIONS)] == 1).sum(axis=1)
    known = out[ANY].notna()
    out[TWO] = (count >= 2).astype(float).where(known)
    physical, mind = (frame[list(PHYSICAL)] == 1).any(axis=1), (frame[list(MIND)] == 1).any(axis=1)
    out[ONLY_PHYSICAL] = (physical & ~mind).astype(float).where(known)
    out[ONLY_MIND] = (mind & ~physical).astype(float).where(known)
    out[BOTH] = (mind & physical).astype(float).where(known)
    return pd.DataFrame(out, index=frame.index)


def load(ages: tuple[int, int] = (3, 17)) -> dict[int, pd.DataFrame]:
    variables = [v for pair in list(CONDITIONS.values()) + list(BROKEN.values()) for v in pair if v]
    wanted = list(dict.fromkeys(DESIGN + PEOPLE + OTHER + list(SCREENER.values()) + variables))
    frames = {}
    for year in YEARS:
        raw = read(year, wanted)
        raw = raw[raw["sc_age_years"].between(*ages)].reset_index(drop=True)
        new = {name: status(raw, *pair) for name, pair in {**CONDITIONS, **BROKEN}.items()}
        new[SHCN] = raw["sc_cshcn"].map({1: 1.0, 2: 0.0})
        # 1 = no health conditions, 2 = never, 3 = sometimes, 4 = usually, 5 = always
        new[LIMITED] = raw["hcability"].map({1: 0.0, 2: 0.0, 3: 0.0, 4: 1.0, 5: 1.0})
        new[OBESITY] = raw["bmiclass"].map({1: 0.0, 2: 0.0, 3: 0.0, 4: 1.0}).where(raw["sc_age_years"] >= 10)
        for label, var in SCREENER.items():
            # Yes to the last follow-up of a screener branch; every other child is a no.
            new[label] = (raw[var] == 1).astype(float).where(raw["sc_cshcn"].notna())
        frame = pd.concat([raw, pd.DataFrame(new)], axis=1)
        frame = pd.concat([frame, combined(frame)], axis=1)
        frame["age_group"] = pd.cut(frame["sc_age_years"], [-1, 2, 5, 11, 17], labels=["0-2", "3-5", "6-11", "12-17"])
        frame["sex"] = frame["sc_sex"].map({1: "Boys", 2: "Girls"})
        race = frame["sc_race_r"].map({1: "White", 2: "Black", 4: "Asian"}).fillna("Other or multiracial")
        frame["race_ethnicity"] = race.mask(frame["sc_hispanic_r"] == 1, "Hispanic")
        frame["income"] = pd.cut(frame["fpl_i1"], [0, 99, 199, 399, 1000],
                                 labels=["Under 100% FPL", "100-199%", "200-399%", "400% or more"])
        frame["insured"] = frame["currins"].map({1: "Insured", 2: "Uninsured"})
        frame["design_stratum"] = (frame["fipsst"].astype(str) + "-" +
                                   frame["stratum"].astype(str).str.upper().str.replace("2A", "2"))
        frames[year] = frame
    return frames


def estimate(frame: pd.DataFrame, measure: str, domain: pd.Series | None = None):
    """Weighted proportion, Taylor linearized standard error (one child per household), n, cases."""
    y = frame[measure].to_numpy(float)
    keep = ~np.isnan(y) if domain is None else ~np.isnan(y) & domain.to_numpy(bool)
    w = np.where(keep, frame["fwc"].to_numpy(float), 0.0)
    y = np.where(keep, y, 0.0)
    p = (w * y).sum() / w.sum()
    z = pd.Series(w * (y - p) / w.sum())
    strata = frame["design_stratum"]
    n_h = z.groupby(strata).transform("size")
    centered = z - z.groupby(strata).transform("mean")
    variance = (centered ** 2 * n_h / (n_h - 1).clip(lower=1)).sum()
    return p, np.sqrt(variance), int(keep.sum()), int(y.sum())


def population(frames: dict) -> dict[int, float]:
    return {year: float(f["fwc"].sum()) for year, f in frames.items()}


def yearly(frames: dict, measures: list[str]) -> pd.DataFrame:
    total = population(frames)
    rows = []
    for measure in measures:
        for year, f in frames.items():
            if f[measure].notna().sum() == 0:
                continue
            p, se, n, cases = estimate(f, measure)
            rows.append({"measure": measure, "year": year, "percent": 100 * p, "se": 100 * se,
                         "low": 100 * (p - 1.96 * se), "high": 100 * (p + 1.96 * se), "n": n, "cases": cases,
                         "children_millions": p * total[year] / 1e6})
    return pd.DataFrame(rows)


def two_year(table: pd.DataFrame, measure: str, years) -> tuple[float, float, float]:
    rows = table[(table.measure == measure) & table.year.isin(years)]
    return rows.percent.mean(), np.sqrt((rows.se ** 2).sum()) / len(rows), rows.children_millions.mean()


def trend(table: pd.DataFrame, measure: str, drop=()) -> tuple[float, float, float]:
    """Precision weighted slope in points per year, its standard error and two-sided p."""
    rows = table[(table.measure == measure) & ~table.year.isin(drop)]
    x, y, w = rows.year.to_numpy(float), rows.percent.to_numpy(), 1 / rows.se.to_numpy() ** 2
    xbar = (w * x).sum() / w.sum()
    slope = (w * (x - xbar) * y).sum() / (w * (x - xbar) ** 2).sum()
    fitted = (w * y).sum() / w.sum() + slope * (x - xbar)
    # Widen the standard error if the points scatter around the line more than sampling explains.
    scatter = max(1.0, (w * (y - fitted) ** 2).sum() / (len(x) - 2))
    se = np.sqrt(scatter / (w * (x - xbar) ** 2).sum())
    return slope, se, 2 * stats.t.sf(abs(slope / se), len(x) - 2)


def verdicts(table: pd.DataFrame, measures: list[str], drop=()) -> pd.DataFrame:
    rows = []
    for measure in measures:
        a, a_se, a_m = two_year(table, measure, START)
        b, b_se, b_m = two_year(table, measure, END)
        se = np.hypot(a_se, b_se)
        slope, slope_se, p = trend(table, measure, drop)
        rows.append({"measure": measure, "start": a, "end": b, "change": b - a, "low": b - a - 1.96 * se,
                     "high": b - a + 1.96 * se, "start_millions": a_m, "end_millions": b_m,
                     "points_per_year": slope, "p": p})
    out = pd.DataFrame(rows)
    out["q"] = multipletests(out.p, method="fdr_bh")[1]
    clear = out.q < 0.05
    out["verdict"] = np.select([clear & (out.low > 0) & (out.points_per_year > 0),
                                clear & (out.high < 0) & (out.points_per_year < 0)],
                               ["Rose", "Fell"], "No clear change")
    return out


def change(frames: dict, measure: str, domain=None) -> dict:
    """Change between the two periods, optionally within a group."""
    values = {}
    for key, years in (("start", START), ("end", END)):
        results = [estimate(frames[y], measure, None if domain is None else domain(frames[y])) for y in years]
        values[key] = (np.mean([r[0] for r in results]), np.sqrt(sum(r[1] ** 2 for r in results)) / len(years))
    diff = values["end"][0] - values["start"][0]
    se = np.hypot(values["start"][1], values["end"][1])
    return {"measure": measure, "start": 100 * values["start"][0], "end": 100 * values["end"][0],
            "change": 100 * diff, "low": 100 * (diff - 1.96 * se), "high": 100 * (diff + 1.96 * se),
            "se": 100 * se}


MIX = ["sc_age_years", "sex", "race_ethnicity", "income", "insured"]


def standardized(frames: dict) -> dict:
    """Every year reweighted to the 2016-2017 mix of age, sex, race, income and insurance."""
    base = pd.concat([frames[y] for y in START])
    targets = {c: (base.groupby(base[c].astype(str)).fwc.sum() / base.fwc.sum()).to_dict() for c in MIX}
    out = {}
    for year, f in frames.items():
        w = f.fwc.to_numpy(float).copy()
        groups = {c: f[c].astype(str).to_numpy() for c in MIX}
        for _ in range(40):
            for column, shares in targets.items():
                total = w.sum()
                for value, share in shares.items():
                    cell = groups[column] == value
                    if cell.any():
                        w[cell] *= share * total / w[cell].sum()
        out[year] = f.assign(fwc=w)
    return out


def groups(frames: dict, measures=(ANY, SHCN)) -> pd.DataFrame:
    splits = [("age_group", ["3-5", "6-11", "12-17"]), ("sex", ["Boys", "Girls"]),
              ("race_ethnicity", ["White", "Black", "Hispanic", "Asian", "Other or multiracial"]),
              ("income", ["Under 100% FPL", "100-199%", "200-399%", "400% or more"]),
              ("insured", ["Insured", "Uninsured"])]
    rows = []
    for measure in measures:
        for column, values in splits:
            for value in values:
                rows.append({"split": column, "group": value,
                             **change(frames, measure, lambda f: f[column] == value)})
    return pd.DataFrame(rows)


MEASURES = HEADLINE + list(CONDITIONS) + [OBESITY] + list(SCREENER)


def main() -> None:
    frames = load()
    table = yearly(frames, MEASURES + [ONLY_PHYSICAL, ONLY_MIND, BOTH])
    table.to_csv(OUT / "yearly.csv", index=False)
    verdicts(table, MEASURES).to_csv(OUT / "verdicts.csv", index=False)
    pd.DataFrame([change(frames, m) for m in (ONLY_PHYSICAL, ONLY_MIND, BOTH, ANY)]).to_csv(OUT / "makeup.csv", index=False)
    groups(frames).to_csv(OUT / "groups.csv", index=False)
    yearly(frames, list(BROKEN)).to_csv(OUT / "broken_series.csv", index=False)
    pd.DataFrame({"year": list(YEARS), "children": [population(frames)[y] for y in YEARS],
                  "interviews": [len(frames[y]) for y in YEARS]}).to_csv(OUT / "population.csv", index=False)


if __name__ == "__main__":
    main()
