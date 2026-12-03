"""Extract the few EM-DAT records this atlas cites.

EM-DAT's terms do not allow redistributing the database or a substantial part of it,
so the raw export stays in data_raw/ (git-ignored) and only a handful of event-level
figures are written to data/emdat_extract.csv, with the required citation.

Source: Emergency Events Database (EM-DAT), UCLouvain / CRED, Brussels, Belgium,
accessed on 2026-12-03, https://www.emdat.be/ (export version 2026-11-27).
Run before build_catalog.py. If the raw export is missing, the existing extract is kept.
"""
import os
import pandas as pd

RAW = "data_raw/emdat_export.xlsx"
OUT = "data/emdat_extract.csv"
CITE = "EM-DAT, UCLouvain / CRED, accessed 2026-12-03, www.emdat.be (version 2026-11-27)"

def main():
    if not os.path.exists(RAW):
        print("no raw EM-DAT export; keeping", OUT); return
    d = pd.read_excel(RAW, "EM-DAT Data")
    d["start"] = pd.to_datetime(dict(year=d["Start Year"], month=d["Start Month"].fillna(1), day=d["Start Day"].fillna(1)), errors="coerce")
    fw = d[d["External IDs"].fillna("").str.contains("TC-2025-000204")].iloc[0]
    # events in the Philippines in the 60 days before Fung-wong began, plus Fung-wong itself
    win = d[(d.ISO == "PHL") & (d.start >= fw.start - pd.Timedelta(days=60)) & (d.start <= fw.start) & (d["Disaster Group"] == "Natural")]
    # Haiti: anything EM-DAT records in the case window (March to June 2024)
    hti = d[(d.ISO == "HTI") & (d.start >= "2024-02-29") & (d.start <= "2024-06-30")]
    rows = []
    for case, sub, role in (("Philippines", win, "prior shock"), ("Haiti", hti, "event in case window")):
        for _, r in sub.sort_values("start").iterrows():
            rows.append(dict(case=case,
                             role="case event" if r["DisNo."] == fw["DisNo."] else role,
                             disno=r["DisNo."], external_ids=r["External IDs"] if pd.notna(r["External IDs"]) else "",
                             event=r["Event Name"] if pd.notna(r["Event Name"]) else r["Disaster Type"],
                             type=r["Disaster Type"], start=r.start.date().isoformat(),
                             total_deaths=r["Total Deaths"], total_affected=r["Total Affected"],
                             appeal=r["Appeal"], declaration=r["Declaration"],
                             location=r["Location"] if pd.notna(r["Location"]) else "",
                             last_update=str(r["Last Update"])[:10], citation=CITE))
    out = pd.DataFrame(rows)
    out.to_csv(OUT, index=False)
    print(out[["case", "role", "disno", "event", "start", "total_deaths", "total_affected"]].to_string())

if __name__ == "__main__":
    main()
