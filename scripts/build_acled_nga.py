"""Weekly conflict counts for Borno State, Nigeria, from an ACLED export (aggregates only).

Run where the export is (ACLED's terms do not allow sharing event-level data, so the
raw file stays on the local machine and only these counts are committed):
    python3 scripts/build_acled_nga.py "<path to ACLED export .csv>" <output folder>
Writes acled_borno_weekly.csv (18 Aug to 22 Dec 2024) and acled_borno_monthly.csv
(2023 to 2024). Political violence = ACLED disorder type "Political violence".
As with Haiti, the counts reflect ACLED as of the download date, not as
decision-makers saw it in 2024.
"""
import sys
import pandas as pd

raw, out = sys.argv[1], sys.argv[2]
a = pd.read_csv(raw, sep=";", low_memory=False, encoding="utf-8-sig",
                usecols=["country", "admin1", "event_date", "disorder_type", "fatalities", "timestamp"])
b = a[(a.country == "Nigeria") & (a.admin1 == "Borno")].copy()
b["d"] = pd.to_datetime(b.event_date)
b["ts"] = pd.to_datetime(b.timestamp, unit="s")
pv = b[b.disorder_type.str.contains("Political violence")]

w = pv[(pv.d >= "2024-08-12") & (pv.d <= "2024-12-29")]
wk = w.groupby(w.d.dt.to_period("W-SUN")).agg(events=("d", "size"), fatalities=("fatalities", "sum"))
wk.index = [p.start_time.date().isoformat() for p in wk.index]
wk.index.name = "week_start"
wk.to_csv(f"{out}/acled_borno_weekly.csv")

m = pv[(pv.d >= "2023-01-01") & (pv.d <= "2024-12-31")]
mo = m.groupby(m.d.dt.to_period("M")).agg(events=("d", "size"), fatalities=("fatalities", "sum"))
mo.index = mo.index.astype(str); mo.index.name = "month"
mo.to_csv(f"{out}/acled_borno_monthly.csv")

win = b[(b.d >= "2024-08-12") & (b.d <= "2024-12-29")]
print(f"weeks {len(wk)}; events in window (all types) {len(win)}; added or last edited after 2024: {(win.ts >= '2025-01-01').mean():.0%}")
print(wk.T.to_string())
