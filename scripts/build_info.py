"""Information environment for the Philippines case (Super Typhoon Fung-wong / Uwan).

Writes data/info_items.csv (dated information products) and data/decision_info.csv
(one row per decision-information pair, with a relation code), then adds both to
site/mapdata.json. Run after build_catalog.py and build_mapdata.py.

Relation codes
  cited                  the decision's document names this item (or its exact reading)
  cited generically      the document names this kind of information but not the item
  available, not cited   issued before the decision date and relevant to it; not mentioned
  same day, order unknown issued on the decision date; which came first is not known
  timing unclear         the decision is dated only to a month
  arrived after          relevant, but issued after the decision

"Relevant" is set by simple rules (see RELEVANT below), not by judgement case by case.
Available is not the same as used: only interviews or after-action reviews can show use.
"""
import csv, json
from datetime import date

Q, S = "quoted", "summarized from source (not quoted)"
# id, issued (YYYY-MM-DD, YYYY-MM-DD HH:MM local, or YYYY-MM), issuer, product, type, topic, area, reading, source title, url, passage, passage_status
ITEMS = [
 ("PHL-I01","2024-12","FNRI (DOST)","2023 National Nutrition Survey results","nutrition baseline","nutrition-baseline","national",
  "Wasting 5.6% and stunting 23.6% among children under five",
  "Rappler: From underweight to overweight: What data says about Filipinos' nutrition","https://www.rappler.com/newsbreak/iq/things-to-know-health-nutrition-status-numbers-filipinos/",
  "23.6% suffer from stunting and 5.6% are dealing with issues of wasting",Q),
 ("PHL-I02","2025-02","House of Representatives CPBRD","Facts in Figures: nutritional status of children under 5 in 2023","nutrition baseline","nutrition-baseline","Bicol Region; MIMAROPA; Caraga",
  "Bicol has the third-highest child wasting rate (8.4%) after MIMAROPA and Caraga",
  "CPBRD: Nutritional status of children under 5 in 2023","https://cpbrd.congress.gov.ph/wp-content/uploads/2025/02/FF2025-03-NUTRITIONAL-STATUS-OF-CHILDREN-UNDER-5-IN-2023.pdf",
  "followed by CARAGA at 9.5% and Region 5-Bicol at 8.4%",Q),
 ("PHL-I00","2025-11-04","OCHA (consolidated rapid assessment)","Typhoon Kalmaegi (Tino) landfall, five days before Uwan","prior shock","prior-shock","Visayas",
  "Kalmaegi made first landfall in Southern Leyte on 4 November; EM-DAT later records 372 deaths and 5.46 million affected",
  "OCHA: Philippines: Super Typhoon Uwan/Fung-wong Consolidated Rapid Assessment Report (20 Nov 2025)","https://reliefweb.int/report/philippines/philippines-super-typhoon-uwanfung-wong-consolidated-rapid-assessment-report-20-november-2025",
  "Tropical Cyclone Kalmaegi (local name Tino) intensified into a typhoon before its first landfall on 04 November in Southern Leyte",Q),
 ("PHL-I03","2025-11-04 11:00","PAGASA","First Tropical Cyclone Advisory on the system later named Uwan","forecast or warning","hazard","Philippine Area of Responsibility",
  "Tropical cyclone outside PAR, advisory issued",
  "PAGASA Tropical Cyclone Preliminary Report: Super Typhoon Uwan (Rev. 1)","https://pubfiles.pagasa.dost.gov.ph/pagasaweb/files/tamss/weather/tcprelimsummary/PAGASA_Prelim_2025_UWAN_rev1.pdf",
  "",S),
 ("PHL-I04","2025-11-05","WFP (from PAGASA, ECMWF and 510 impact model)","Readiness trigger reading for the anticipatory action framework","trigger reading","hazard","northern Luzon",
  "Forecast of 185 km/h at landfall, above the 177 km/h readiness threshold",
  "WFP Anticipatory Action Activation: Super Typhoon Uwan, Philippines","https://docs.wfp.org/api/documents/WFP-0000170277/download","",S),
 ("PHL-I05","2025-11-06","OCHA","CERF anticipatory action activation reading","trigger reading","hazard","northern Luzon",
  "Wind speed above the 185 km/h observational threshold",
  "OCHA Flash Update No. 2, Kalmaegi/Tino and Fung-wong/Uwan (11 Nov 2025)","https://reliefweb.int/report/philippines/philippines-tropical-cyclones-kalmaegitino-and-fung-wonguwan-flash-update-no-2-11-november-11-pm-local-time","",S),
 ("PHL-I06","2025-11-07","UNICEF","Press release on Tino with warning of Uwan","forecast or warning","hazard","national",
  "Uwan expected to enter the country over the weekend",
  "UNICEF: Back-to-Back emergencies pushing children and families to the brink","https://www.unicef.org/philippines/press-releases/back-back-emergencies-pushing-children-and-families-brink-unicef-expresses-concerns",
  "With Super typhoon Uwan expected to enter the country over the weekend",Q),
 ("PHL-I07","2025-11-07 17:00","PAGASA","Tropical Cyclone Bulletin No. 1: Signal No. 1; forecast super typhoon","forecast or warning","hazard","Bicol, Eastern Visayas",
  "Forecast 185 km/h super typhoon 305 km east of Virac by 2 AM, 9 Nov",
  "PAGASA Tropical Cyclone Bulletin No. 1, Uwan","https://pubfiles.pagasa.dost.gov.ph/tamss/weather/bulletin/TCB%231_uwan.pdf",
  "13.8 127.0 305 km East of Virac, Catanduanes 185 STY",Q),
 ("PHL-I08","2025-11-07","Philippine Red Cross (from forecasts)","Early action protocol trigger reading","trigger reading","hazard","Central or Northern Luzon",
  "185 km/h forecast for Central or Northern Luzon, 72 hours before landfall",
  "IFRC Early Action Protocol Activation Report, Philippines Typhoon, MDRPH550","https://reliefweb.int/report/philippines/philippines-typhoon-early-action-protocol-activation-operation-no-mdrph550-30-april-2026","",S),
 ("PHL-I09","2025-11-08 17:00","PAGASA","Tropical Cyclone Bulletin No. 5: Signal No. 3","forecast or warning","hazard","Catanduanes; eastern Camarines Sur",
  "Storm-force winds expected in Catanduanes and eastern Camarines Sur",
  "PAGASA Tropical Cyclone Bulletin No. 5, Uwan","https://pubfiles.pagasa.dost.gov.ph/tamss/weather/bulletin/TCB%235_uwan.pdf",
  "Catanduanes, the eastern portion of Camarines Sur",Q),
 ("PHL-I10","2025-11-09 08:00","PAGASA","Signal No. 5 raised (highest level)","forecast or warning","hazard","Bicol Region; Quezon",
  "Typhoon-force winds; super typhoon",
  "Manila Bulletin: PAGASA raises Signal No. 5 as 'Uwan' intensifies into super typhoon","https://mb.com.ph/2025/11/09/pagasa-raises-signal-no-5-as-uwan-intensifies-into-super-typhoon",
  "raised Tropical Cyclone Wind Signal No. 5 over parts of Bicol Region and Quezon province",Q),
 ("PHL-I11","2025-11-09 10:00","Office of Civil Defense","Pre-emptive evacuation count","impact or displacement","impact","10 regions",
  "Nearly one million people pre-emptively evacuated",
  "Manila Bulletin: Super Typhoon 'Uwan' felt in Bicol; close to 1M individuals preemptively evacuated","https://mb.com.ph/2025/11/09/super-typhoon-uwan-felt-in-bicol-over-101k-individuals-preemptively-evacuated",
  "nearly one million individuals have been preemptively evacuated across 10 regions",Q),
 ("PHL-I12","2025-11-09 14:00","PAGASA","Storm surge warning","forecast or warning","hazard","24 coastal provinces",
  "Waves could exceed three meters within 48 hours",
  "Manila Bulletin: 8 areas under Signal No. 5 as 'Uwan' barrels toward Luzon","https://mb.com.ph/2025/11/09/8-areas-under-signal-no-5-as-uwan-barrels-toward-luzon",
  "A storm surge warning has been raised for Cagayan, Isabela",Q),
 ("PHL-I13","2025-11-09 21:10","PAGASA","Landfall","event","hazard","Dinalungan, Aurora",
  "Landfall at 1310 UTC (9:10 PM local time)",
  "PAGASA Tropical Cyclone Preliminary Report: Super Typhoon Uwan (Rev. 1)","https://pubfiles.pagasa.dost.gov.ph/pagasaweb/files/tamss/weather/tcprelimsummary/PAGASA_Prelim_2025_UWAN_rev1.pdf",
  "Dinalungan, Aurora: 1310 UTC, 09 November 2025",Q),
 ("PHL-I14","2025-11-10","UNICEF","Humanitarian Situation Report No. 1","needs assessment","impact","national",
  "Response plan in preparation with government clusters",
  "UNICEF Philippines: Humanitarian situation report, as of 10 November 2025","https://www.unicef.org/philippines/reports/humanitarian-situation-report-super-typhoon-uwan-and-recent-emergencies",
  "UNICEF is preparing a multisectoral response plan",Q),
 ("PHL-I15","2025-11-10","NDRRMC","Situation report: evacuation and house damage","impact or displacement","impact","national",
  "1,276,236 pre-emptively evacuated; 966 houses partly and 78 totally damaged",
  "Asia News Network: At least 2 dead, over 1.2 million evacuated as Super Typhoon Fung Wong whips Luzon","https://asianews.network/?p=237606",
  "A total of 1,276,236 were preemptively evacuated in several regions nationwide.",Q),
 ("PHL-I16","2025-11-11 23:00","OCHA / Nutrition Cluster","Flash Update No. 2: nutrition cluster monitoring; requests for nutrition commodities","nutrition supply","nutrition-supply","Region VII",
  "Requests for F-75 and RUTF to Region VII being processed",
  "OCHA Flash Update No. 2, Kalmaegi/Tino and Fung-wong/Uwan (11 Nov 2025)","https://reliefweb.int/report/philippines/philippines-tropical-cyclones-kalmaegitino-and-fung-wonguwan-flash-update-no-2-11-november-11-pm-local-time",
  "The Nutrition Cluster, co-led by UNICEF, NNC, and DOH, continues to monitor the situation",Q),
 ("PHL-I17","2025-11-12 06:00","DSWD","DROMIC Report No. 10 on Uwan","impact or displacement","impact","national",
  "Affected and displaced families by region",
  "UNICEF UK: Over 1.7 million children live in areas affected by strongest typhoon to hit the Philippines this year","https://www.unicef.org.uk/press-releases/over-1-7-million-children-live-in-areas-affected-by-strongest-typhoon-to-hit-the-philippines-this-year",
  "DROMIC Report #10 on the effects of Super Typhoon “Uwan” as of 12 November 6AM",Q),
 ("PHL-I18","2025-11-13","UNICEF","Humanitarian Situation Report No. 2","nutrition supply","nutrition-supply","affected areas",
  "Early reports of stock-outs of nutrition supplies",
  "UNICEF Philippines: Humanitarian situation report, as of 13 November 2025","https://www.unicef.org/philippines/reports/humanitarian-situation-report-super-typhoon-uwan-and-recent-emergencies-0",
  "stock-outs of nutrition supplies",Q),
 ("PHL-I19","2025-11-13","UNICEF","Press release: children in affected areas","impact or displacement","impact","national",
  "More than 1.7 million children affected",
  "UNICEF Canada: Over 1.7 million children live in areas affected by strongest typhoon","https://www.unicef.ca/fr/node/13921",
  "More than 1.7 million children are impacted by Super Typhoon Fung-wong",Q),
 ("PHL-I20","2025-11-26","NDRRMC","Situation Report No. 24","impact or displacement","impact","national",
  "2,242,319 people affected; 33 deaths under validation",
  "PAGASA Tropical Cyclone Preliminary Report: Super Typhoon Uwan (Rev. 1)","https://pubfiles.pagasa.dost.gov.ph/pagasaweb/files/tamss/weather/tcprelimsummary/PAGASA_Prelim_2025_UWAN_rev1.pdf","",S),
 ("PHL-I21","2025-12-03","UNICEF","Humanitarian Situation Report No. 4","nutrition supply","nutrition-supply","regions with shortages",
  "Nutrition commodities being procured for regions with supply shortages",
  "UNICEF Philippines Humanitarian Situation Report No. 4 (21 Nov to 3 Dec 2025)","https://reliefweb.int/report/philippines/unicef-philippines-humanitarian-situation-report-no-4-super-typhoon-uwan-and-recent-emergencies-reporting-period-21-november-3-december-2025",
  "is procuring nutrition commodities and other essential supplies to support regions experiencing supply shortages",Q),
 ("PHL-I22","2025-12-17","UNICEF (rapid needs assessment)","Humanitarian Situation Report No. 5","nutrition needs","nutrition-needs","Catanduanes; Camarines Sur",
  "101 children with severe acute malnutrition identified",
  "UNICEF Philippines Humanitarian Situation Report No. 5 (17 Dec 2025)","https://www.unicef.org/media/177621/file/Philippines-Humanitarian-Situation-Report-5-%28Multiple-typhoons-and-earthquakes%29,-17-December-2025.pdf","",S),
]

# What each decision's document cites (manual, from info_cited and trigger_detail in the catalog)
CITED = {
 "PHL-FW25-01": {"PHL-I05": "cited"},
 "PHL-FW25-02": {"PHL-I04": "cited"},
 "PHL-FW25-03": {"PHL-I08": "cited"},
 "PHL-FW25-04": {"PHL-I03": "cited generically", "PHL-I07": "cited generically"},
 "PHL-FW25-08": {"PHL-I07": "cited generically", "PHL-I09": "cited generically", "PHL-I10": "cited generically"},
 "PHL-FW25-11": {"PHL-I16": "cited"},
 "PHL-FW25-12": {"PHL-I22": "cited"},
 "PHL-FW25-13": {"PHL-I15": "cited generically", "PHL-I17": "cited generically"},
 "PHL-FW25-25": {"PHL-I06": "cited"},
}
NUTRITION_TOPICS = {"nutrition-baseline", "nutrition-supply", "nutrition-needs"}

def relevant(dec, topic):
    nut = dec["choice_group"] == "Nutrition" or dec["nutrition_link"] in ("treatment", "prevention", "treatment (referral)")
    consumption = "consumption" in str(dec["response_level1"]) or dec["choice_group"] in ("Cash or voucher", "Food in kind")
    if topic == "prior-shock":
        return True
    if topic == "hazard":
        return dec["phase"] == "before"
    if topic == "impact":
        return dec["phase"] == "after"
    if topic == "nutrition-baseline":
        return nut or consumption
    if topic in ("nutrition-supply", "nutrition-needs"):
        return nut or (consumption and dec["phase"] == "after")
    return False

def day(s):
    s = s[:10]
    if len(s) == 7:
        return None
    return date.fromisoformat(s)

def month_only(s):
    return len(s) == 7

def main():
    with open("data/catalog_pilot.csv") as f:
        decs = [r for r in csv.DictReader(f) if r["case"] == "Philippines"]
    with open("data/info_items.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["info_id","case","issued","issuer","product","info_type","topic","area","reading","source_title","source_url","passage","passage_status"])
        for it in ITEMS:
            w.writerow([it[0], "Philippines"] + list(it[1:]))
    links = []
    for d in decs:
        e = d["entry_id"]; ds = d["decision_date"]
        a, b = (ds.split("/") + [ds])[:2] if "/" in ds else (ds, ds)
        for it in ITEMS:
            iid, issued, topic = it[0], it[1], it[5]
            if iid in CITED.get(e, {}):
                rel = CITED[e][iid]
            else:
                if not relevant(d, topic):
                    continue
                if month_only(issued):
                    idate_end = date(int(issued[:4]), int(issued[5:7]), 28)
                else:
                    idate_end = day(issued)
                if month_only(a):
                    # decision known only to a month
                    if idate_end.strftime("%Y-%m") == a:
                        rel = "timing unclear"
                    elif idate_end.strftime("%Y-%m") < a:
                        rel = "available, not cited"
                    else:
                        rel = "arrived after"
                else:
                    da, db = day(a), day(b)
                    if month_only(issued) or idate_end < da:
                        rel = "available, not cited"
                    elif idate_end == da:
                        rel = "same day, order unknown"
                    elif idate_end > db:
                        # only keep 'arrived after' for nutrition information
                        if topic not in NUTRITION_TOPICS:
                            continue
                        rel = "arrived after"
                    else:
                        rel = "same day, order unknown"
            links.append((e, iid, rel))
    with open("data/decision_info.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["entry_id","info_id","relation"]); w.writerows(links)
    # add to site data
    j = json.load(open("site/mapdata.json"))
    keys = ["id","issued","issuer","product","type","topic","area","reading","title","url","passage","pstatus"]
    j["info"] = [dict(zip(keys, it)) for it in ITEMS]
    j["links"] = [{"e": e, "i": i, "r": r} for e, i, r in links]
    json.dump(j, open("site/mapdata.json", "w"), ensure_ascii=False, separators=(",", ":"))
    from collections import Counter
    print(len(ITEMS), "items;", len(links), "links;", Counter(r for _, _, r in links))

if __name__ == "__main__":
    main()
