"""Single and multiple conditions: intervals and sensitivity tests. Added after the main results."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from statsmodels.stats.multitest import multipletests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import study as s

ONE = "Exactly one condition"
NAMES = list(s.CONDITIONS)
# Labels that often describe the same child's developmental difficulty.
CLUSTER = ["Developmental delay", "Speech or language disorder", "Learning disability", "Intellectual disability"]


def indicators(frame, names, groups=()):
    """Exactly one and two or more, with each group of names counted as a single condition."""
    block = frame[names].copy()
    for label, members in groups:
        block[label] = s.any_of(block, members, len(members) - 1)
        block = block.drop(columns=members)
    count = (block == 1).sum(axis=1)
    known = s.any_of(frame, names, 2).notna()
    return frame.assign(**{ONE: (count == 1).astype(float).where(known), s.TWO: (count >= 2).astype(float).where(known)})


def definitions():
    without = lambda drop: [n for n in NAMES if n not in drop]
    return {"All 18 conditions": (NAMES, ()),
            "Four developmental and learning labels counted as one": (NAMES, [("Development", CLUSTER)]),
            "Anxiety and depression counted as one": (NAMES, [("Mood", ["Anxiety", "Depression"])]),
            "Excluding anxiety": (without(["Anxiety"]), ()),
            "Excluding ADHD": (without(["ADHD"]), ()),
            "Excluding autism": (without(["Autism"]), ())}


def main():
    frames = s.load()
    rows = []
    for label, (names, groups) in definitions().items():
        group = {y: indicators(f, names, groups) for y, f in frames.items()}
        for measure in (ONE, s.TWO):
            rows.append({"definition": label, **s.change(group, measure)})
    sens = pd.DataFrame(rows)
    sens.to_csv(s.OUT / "multiple_sensitivity.csv", index=False)

    base = {y: indicators(f, NAMES) for y, f in frames.items()}
    s.yearly(base, [ONE, s.TWO]).to_csv(s.OUT / "multiple_yearly.csv", index=False)

    # Among children with each condition: share with at least one other, and with each other.
    summary, pairs = [], []
    for a in NAMES:
        others = [b for b in NAMES if b != a]
        group = {y: f.assign(other=s.any_of(f, others, 2)) for y, f in frames.items()}
        domain = lambda f, a=a: f[a] == 1
        c = s.change(group, "other", domain)
        cases = {k: sum(int(((group[y][a] == 1) & group[y]["other"].notna()).sum()) for y in years)
                 for k, years in (("then", s.START), ("now", s.END))}
        summary.append({"condition": a, **{k: c[k] for k in ("start", "end", "change", "low", "high", "se")},
                        "n_then": cases["then"], "n_now": cases["now"]})
        for b in others:
            results = [s.estimate(group[y], b, domain(group[y])) for y in s.END]
            p = np.mean([r[0] for r in results])
            se = np.sqrt(sum(r[1] ** 2 for r in results)) / len(results)
            pairs.append({"condition": a, "other": b, "percent": 100 * p, "se": 100 * se,
                          "cases": sum(r[3] for r in results)})
    summary = pd.DataFrame(summary)
    from scipy import stats
    summary["q"] = multipletests(2 * stats.norm.sf(np.abs(summary.change / summary.se)), method="fdr_bh")[1]
    summary.to_csv(s.OUT / "multiple_by_condition.csv", index=False)
    pd.DataFrame(pairs).to_csv(s.OUT / "multiple_pairs.csv", index=False)

    print(sens[["definition", "measure", "start", "end", "change", "low", "high"]].round(2).to_string(index=False))
    print(summary.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
