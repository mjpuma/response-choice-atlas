"""Weekly conflict counts for Yemen (whole country) and South Sudan's four flood-hit states,
from an ACLED export (aggregates only).

Run where the export is (ACLED's terms do not allow sharing event-level data, so the
raw file stays on the local machine and only these counts are committed):
    python3 scripts/build_acled_yem_ssd.py "<path to ACLED export .csv>" <output folder>
Writes acled_yemen_weekly.csv (16 Oct to 10 Dec 2017) and acled_ssd_weekly.csv
(13 May to 15 Dec 2024, Jonglei, Unity, Northern Bahr el Ghazal and Warrap).
Political violence = ACLED disorder type "Political violence". As with Haiti and Borno,
the counts reflect ACLED as of the download date, not as decision-makers saw them at the time.
"""
import sys
import pandas as pd

raw, out = sys.argv[1], sys.argv[2]
head = open(raw, encoding="utf-8-sig").readline()
sep = ";" if head.count(";") > head.count(",") else ","
a = pd.read_csv(raw, sep=sep, low_memory=False, encoding="utf-8-sig",
                usecols=["country", "admin1", "event_date", "disorder_type", "fatalities", "timestamp"])
a["d"] = pd.to_datetime(a.event_date)
a["ts"] = pd.to_datetime(a.timestamp, unit="s")

SSD_STATES = ["Jonglei", "Unity", "Northern Bahr el Ghazal", "Warrap"]
JOBS = (("acled_yemen_weekly.csv", a.country == "Yemen", "2017-10-16", "2017-12-10", "2018-01-01"),
        ("acled_ssd_weekly.csv", (a.country == "South Sudan") & a.admin1.isin(SSD_STATES), "2024-05-13", "2024-12-15", "2025-01-01"))
for name, mask, d0, d1, later in JOBS:
    b = a[mask & (a.d >= d0) & (a.d <= d1)]
    pv = b[b.disorder_type.str.contains("Political violence", na=False)]
    wk = pv.groupby(pv.d.dt.to_period("W-SUN")).agg(events=("d", "size"), fatalities=("fatalities", "sum"))
    wk.index = [p.start_time.date().isoformat() for p in wk.index]
    wk.index.name = "week_start"
    wk.to_csv(f"{out}/{name}")
    print(f"{name}: weeks {len(wk)}; events in window (all types) {len(b)}; "
          f"added or last edited after the event year: {(b.ts >= later).mean():.0%}")
    print(wk.T.to_string())
