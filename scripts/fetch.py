"""Download the public NSCH child files and the NHIS child summary table into data/."""
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
CENSUS = "https://www2.census.gov/programs-surveys/nsch/datasets"
NHIS = "https://data.cdc.gov/resource/wxz7-ekz9.csv?$limit=50000"


def get(url: str, dest: Path) -> None:
    if dest.exists():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url, headers={"User-Agent": "research-data-fetch"})
    with urllib.request.urlopen(request, timeout=120) as response:
        dest.write_bytes(response.read())
    print(f"{dest.name}: {dest.stat().st_size / 1e6:.1f} MB")


def unzip(archive: Path) -> None:
    target = archive.with_suffix("")
    if target.exists():
        return
    with zipfile.ZipFile(archive) as z:
        z.extractall(target)


for year in range(2016, 2026):
    stem = f"nsch_{year}{'e' if year == 2023 else ''}"
    names = [f"{stem}_topical_Stata.zip"]
    if year <= 2021:
        names.append(f"nsch_{year}_data_correction_STATA.zip")
    for name in names:
        get(f"{CENSUS}/{year}/{name}", RAW / str(year) / name)
        unzip(RAW / str(year) / name)

get(NHIS, ROOT / "data" / "nhis_child_summary.csv")
