"""Pass 1a: raw files against the Census Bureau's own frequency codebooks (all ages).

Usage: python verify/pass1_codebook.py 2016=<codebook text> 2025=<codebook text>
The codebooks are NSCH_<year>_Topical_Frequencies.pdf from census.gov, saved as text.
"""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import study as s

USED = sorted({v for pair in s.CONDITIONS.values() for v in pair if v}
              | {"sc_cshcn", "hcability", "bmiclass"} | set(s.SCREENER.values()))
NOT_AN_ANSWER = ("logical skip", "no valid response", "not in universe", "suppressed")


HEADER = re.compile(r"^([A-Z0-9_]+) (?:Freq|Unweighted) % Weighted %$")
PAGE = re.compile(r"^(Page \d+ of \d+|National Survey of Children.*|Topical Public Use.*|\d{1,2}/\d{1,2}/\d{2,4}.*|\d+)$")
ROW = re.compile(r"^(.*?)\s+([\d,]+)\s+[<\d.]+%\s+([\d,]+)\s+[<\d.]+%$")


def codebook(path: str) -> dict:
    lines = [x.strip() for x in Path(path).read_text().splitlines()]
    lines = [x for x in lines if x and not PAGE.match(x)]
    out = {}
    for i, line in enumerate(lines):
        head = HEADER.match(line)
        if not head:
            continue
        rows = []
        wrapped = ""
        for row in lines[i + 1:]:
            m = ROW.match((wrapped + " " + row).strip())
            if not m:
                # a long 2016 answer label runs onto a second line
                if not wrapped and re.match(r'^(\d+|\.[A-Z]) = "', row):
                    wrapped = row
                    continue
                break
            wrapped = ""
            if not any(word in m.group(1).lower() for word in NOT_AN_ANSWER):
                rows.append((m.group(1), int(m.group(2).replace(",", "")), int(m.group(3).replace(",", ""))))
        out[head.group(1).lower()] = rows
    return out


checks = []
for argument in sys.argv[1:]:
    year, path = argument.split("=")
    year = int(year)
    book = codebook(path)
    raw = s.read(year, USED + ["fwc"])
    for variable in USED:
        if raw[variable].notna().sum() == 0 or variable not in book:
            checks.append({"year": year, "variable": variable, "answer": "not found", "match": False})
            continue
        counts = raw.groupby(variable).agg(n=("fwc", "size"), weighted=("fwc", "sum")).sort_index()
        for (label, n, weighted), (code, mine) in zip(book[variable], counts.iterrows()):
            checks.append({"year": year, "variable": variable, "answer": label, "census_n": n,
                           "file_n": int(mine.n), "census_weighted": weighted, "file_weighted": round(mine.weighted),
                           "match": n == mine.n and abs(weighted - mine.weighted) <= max(2, 1e-6 * weighted)})
        if len(book[variable]) != len(counts):
            checks.append({"year": year, "variable": variable, "answer": "different number of answers", "match": False})
table = pd.DataFrame(checks)
table.to_csv(s.OUT / "verify" / "pass1_codebook.csv", index=False)
print(table.groupby("year").match.agg(["size", "sum"]))
print(table[~table.match].to_string(index=False))
