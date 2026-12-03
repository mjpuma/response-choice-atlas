"""Weekly conflict counts for Haiti from an ACLED export (aggregates only).

Reads data_raw/acled_export.csv (git-ignored; ACLED's terms do not allow sharing
the event-level data) and writes data/acled_haiti_weekly.csv and
data/acled_haiti_monthly.csv. Political violence = ACLED disorder type
"Political violence" (battles, violence against civilians, explosions, and
riots coded as political violence).

The file reflects ACLED as of the download date, not as decision-makers saw it
in 2024: ACLED adds sources and revises events, and each event's timestamp
records its last change. The script reports how much of the window was added
or edited after 2024.
"""
import pandas as pd

RAW = "data_raw/acled_export.csv"
CITE = "ACLED (Armed Conflict Location & Event Data), www.acleddata.com, export of 3 December 2026"

a = pd.read_csv(RAW, sep=";", low_memory=False, encoding="utf-8-sig")
h = a[a.country == "Haiti"].copy()
h["d"] = pd.to_datetime(h.event_date)
h["ts"] = pd.to_datetime(h.timestamp, unit="s")
pv = h[h.disorder_type.str.contains("Political violence")]

w = pv[(pv.d >= "2024-01-01") & (pv.d <= "2024-07-07")]
wk = w.groupby(w.d.dt.to_period("W-SUN")).agg(events=("d", "size"), fatalities=("fatalities", "sum"))
wk.index = [p.start_time.date().isoformat() for p in wk.index]
wk.index.name = "week_start"
wk.to_csv("data/acled_haiti_weekly.csv")

m = pv[(pv.d >= "2023-01-01") & (pv.d <= "2024-07-31")]
mo = m.groupby(m.d.dt.to_period("M")).agg(events=("d", "size"), fatalities=("fatalities", "sum"),
                                         ouest_events=("admin1", lambda s: int((s == "Ouest").sum())))
mo.index = mo.index.astype(str); mo.index.name = "month"
win = h[(h.d >= "2024-01-01") & (h.d <= "2024-06-30")]
mo.to_csv("data/acled_haiti_monthly.csv")

edited = (win.ts >= "2025-01-01").mean()
print(f"weeks {len(wk)} | Jan-Jun 2024 events (all types) {len(win)}; added or last edited after 2024: {edited:.0%}")
print(mo.loc["2024-01":"2024-06", ["events", "fatalities"]].T.to_string())
