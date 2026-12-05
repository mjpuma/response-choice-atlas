"""Information environment for both cases: Super Typhoon Fung-wong / Uwan (Philippines)
and the armed-group offensive in Haiti (March to June 2024).

Writes data/info_items.csv (dated information products) and data/decision_info.csv
(one row per decision-information pair, with a relation code), then adds both to
data/mapdata.json, then splits it into site/data/ (common.json plus one file per case, so a
phone loads only the case it opens). Run after build_catalog.py and build_mapdata.py.

Relation codes
  cited                  the decision's document names this item (or its exact reading)
  cited generically      the document names this kind of information but not the item
  available, not cited   issued before the decision date and relevant to it; not mentioned
  same day, order unknown issued on the decision date; which came first is not known
  timing unclear         the decision is dated only to a month
  arrived after          relevant, but issued after the decision

"Relevant" is set by simple rules (see RELEVANT below), not by judgement case by case.
Available is not the same as used: only interviews or after-action reviews can show use.
Haiti items are dated by public release (ReliefWeb posting or the issuer's news release);
an item known only to a month carries the month.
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

ITEMS_HTI = [
 ("HTI-I01","2024-03-09","IOM","Displacement tracking and news release, first week of the offensive","displacement","displacement","Port-au-Prince; national",
  "15,000 people newly displaced in one week; 362,000 displaced nationally (round 6, data to 3 March)",
  "IOM: Waves of Violence Storm Port-au-Prince in Haiti Further Displacing Thousands (9 Mar 2024)","https://www.iom.int/news/waves-violence-storm-port-au-prince-haiti-further-displacing-thousands",
  "15,000 people have been displaced within just one week",Q),
 ("HTI-I02","2024-03-18","FEWS NET","Food Security Outlook, February to September 2024","food security analysis","food-security","national; Cité Soleil",
  "Cité Soleil in Emergency (Phase 4), most of the country in Crisis (Phase 3); emergency food aid reached under 10% of people in need in 2023; violent events in January up 70% on a year earlier (ACLED)",
  "FEWS NET: Haiti Food Security Outlook February to September 2024 (posted on ReliefWeb 18 Mar 2024)","https://fews.net/latin-america-and-caribbean/haiti/food-security-outlook/february-2024",
  "Emergency (IPC Phase 4) food insecurity persists in this municipality",Q),
 ("HTI-I03","2024-03-22","IPC (CNSA, FAO, WFP)","Acute food insecurity projection update, March to June 2024","food security analysis","food-security","national",
  "4.97 million people (half the analysed population) in Phase 3 or worse, 1.64 million in Phase 4",
  "WFP: New IPC data confirms record levels of hunger in Haiti (22 Mar 2024)","https://www.wfp.org/news/new-ipc-data-confirms-record-levels-hunger-haiti",
  "4.97 million people face crisis or worse levels of acute food insecurity",Q),
 ("HTI-I04","2024-03","IPC (Ministry of Health with UNICEF, FAO, WFP, WHO)","First IPC acute malnutrition analysis, December 2023 to November 2024","nutrition baseline","nutrition-baseline","national; Croix-des-Bouquets",
  "About 277,000 children acutely malnourished over the year, 125,000 of them severely; Croix-des-Bouquets Critical (Phase 4)",
  "EC Knowledge4Policy: Haiti acute malnutrition situation December 2023 to May 2024, projection June to November 2024","https://knowledge4policy.ec.europa.eu/publication/haiti-acute-malnutrition-situation-december-2023-may-2024-projection-june-november-2024_en",
  "nearly 277,000 children aged 6 to 59 months",Q),
 ("HTI-I05","2024-05","FEWS NET","Key Message Update, May 2024","food security analysis","food-security","national; Port-au-Prince",
  "Violent events and deaths down about 60% in April and May from March (ACLED); gangs still taxing the main roads; Cité Soleil still in Emergency",
  "FEWS NET: Haiti Key Message Update May 2024","https://fews.net/latin-america-and-caribbean/haiti/key-message-update/may-2024",
  "an approximate 60 percent drop in the number of violent events and deaths",Q),
 ("HTI-I06","2024-06-18","IOM (DTM with DGPC)","Displacement report, round 7","displacement","displacement","national; southern region",
  "578,074 people displaced, up 60% since March; displaced people in the southern region more than doubled, from 116,000 to 270,000",
  "IOM: Protracted Crises in Haiti Drive 60 Per Cent Increase in Displacement since March (18 Jun 2024)","https://www.iom.int/news/protracted-crises-haiti-drive-60-cent-increase-displacement-march",
  "a 60 per cent increase since March",Q),
 ("HTI-I07","2024-08-03","FEWS NET","Food Security Outlook, June 2024 to January 2025 (analysis as of 14 June; first public report of it found on 3 August)","nutrition needs","nutrition-needs","Cité Soleil",
  "Severe acute malnutrition in Cité Soleil at 2.13%, above the WHO emergency threshold of 2%; emergency food aid reached under 4% of the population from January to March",
  "FEWS NET: Haiti Food Security Outlook June 2024 to January 2025","https://fews.net/latin-america-and-caribbean/haiti/food-security-outlook/june-2024",
  "the rate of severe acute malnutrition is set at 2.13 percent",Q),
]
ITEMS_NGA = [
 ("NGA-I01","2024-03","Cadre Harmonisé (Government of Nigeria with partners)","Cadre Harmonisé analysis, March 2024","food security analysis","food-security","national",
  "Some 32 million people across Nigeria already facing acute hunger",
  "WFP: WFP and Borno Government provide hot meals to people displaced by worst floods in 30 years (12 Sep 2024), citing the March 2024 Cadre Harmonisé","https://www.wfp.org/news/wfp-and-borno-government-provide-hot-meals-people-displaced-worst-floods-30-years-northeast",
  "Some 32 million people in the country are already facing acute hunger.",Q),
 ("NGA-I02","2024-04-16","NIHSA (Federal Ministry of Water Resources and Sanitation)","Annual Flood Outlook 2024","flood outlook","hazard","national; Borno named",
  "148 local government areas in 31 states at high flood risk from April to November; Borno among the high-risk states",
  "Federal Ministry of Information: FG unveils 2024 Annual Flood Outlook","https://fmino.gov.ng/fg-unveils-2024-annual-flood-outlook-afo/",
  "identified 148 local government areas spanning 31 states in Nigeria as high flood risk areas",Q),
 ("NGA-I03","2024-07","MSF","Malnutrition admissions in northern Nigeria","nutrition needs","nutrition-needs","Maiduguri",
  "MSF's Maiduguri inpatient centre admitted 1,250 severely malnourished children with complications in April 2024, double April 2023",
  "MSF: Nigeria: significant spikes in numbers of malnourished children require urgent action","https://msfsouthasia.org/nigeria-significant-spikes-in-numbers-of-malnourished-children-require-urgent-action",
  "admitted 1,250 severely malnourished children with complications to the inpatient therapeutic feeding centre",Q),
 ("NGA-I04","2024-08","Nutrition sector (SMART survey)","Northeast Nigeria nutrition SMART survey, August 2024","nutrition baseline","nutrition-baseline","Maiduguri and Jere",
  "Almost a quarter of children under five in Maiduguri and Jere acutely malnourished: the worst nutrition crisis there in nearly 15 years",
  "OCHA Flash Update 3, Maiduguri (MMC) and Jere floods (18 Sep 2024), reporting the August survey","https://reliefweb.int/report/nigeria/nigeria-floods-maiduguri-mmc-and-jere-floods-flash-update-3-18-september-2024",
  "Almost a quarter of children under five are acutely malnourished",Q),
 ("NGA-I05","2024-09-05","Borno State Government","Inspection of the Alau Dam by the Secretary to the State Government","official assurance","hazard","Maiduguri",
  "After residents' warnings about the full reservoir, officials inspected the dam and said Maiduguri was safe, four days before it failed",
  "Sahara Reporters: Governor Zulum ignored flood warnings (12 Sep 2024)","https://saharareporters.com/2024/09/12/governor-zulum-ignored-flood-warnings-borno-govts-false-assurance-leaves-30-dead-1",
  "inspected the Alau Dam on September 5 and assured the public that Maiduguri was safe",Q),
 ("NGA-I06","2024-09-10","OCHA","Flash Update 1: Maiduguri and Jere floods","impact report","impact","Maiduguri and Jere",
  "More than 239,000 people affected; about 50,000 evacuated to Bakasi camp; the flood came at the height of a food and nutrition crisis",
  "OCHA Flash Update 1, Maiduguri (MMC) and Jere floods (10 Sep 2024)","https://reliefweb.int/report/nigeria/nigeria-floods-maiduguri-mmc-and-jere-floods-flash-update-1-10-september-2024",
  "More than 239,000 people are affected following severe flash flooding",Q),
 ("NGA-I07","2024-09-13","IOM DTM","Flood situation report, Borno State","impact report","impact","Borno; Maiduguri worst affected",
  "Affected people counted by local government area; Maiduguri Metropolitan Council the worst affected",
  "IOM DTM: Nigeria flood situation report, Borno State (13 Sep 2024)","https://logcluster.org/sites/default/files/public/2024-09/borno-flood-situation-report-13-september-2024final.pdf",
  "Maiduguri Metropolitan Council (M.M.C.) recorded the highest number of affected individuals",Q),
 ("NGA-I08","2024-09-18","OCHA","Flash Update 3: Maiduguri and Jere floods","nutrition supply","nutrition-supply","Maiduguri and Jere",
  "Three warehouses holding nutrition commodities flooded; 13 supplementary feeding sites (70%) suspended; 44,000 children under five, 7,700 with severe acute malnutrition, need urgent help",
  "OCHA Flash Update 3, Maiduguri (MMC) and Jere floods (18 Sep 2024)","https://reliefweb.int/report/nigeria/nigeria-floods-maiduguri-mmc-and-jere-floods-flash-update-3-18-september-2024",
  "Three warehouses were also affected by the floods with nutrition commodities",Q),
 ("NGA-I09","2024-09-23","UNICEF","Situation report, Maiduguri flood response (10 to 23 Sep)","impact report","impact","Maiduguri",
  "State Cold Store flooded and 1.1 million vaccines destroyed; 4 of 10 hospitals treating severe malnutrition affected",
  "UNICEF Nigeria Situation Report, Maiduguri Flood Response, 10 to 23 Sep 2024","https://reliefweb.int/report/nigeria/unicef-nigeria-situation-report-maiduguri-flood-response-10-sep-23-sep-2024",
  "the flooding of the Cold Store resulted in the destruction of 1.1m vaccines",Q),
 ("NGA-I10","2024-10-04","Borno State authorities (reported by OCHA)","Cholera outbreak declared in Borno","impact report","impact","Borno",
  "Cholera declared in Borno on 4 October, after outbreaks in Adamawa (21 September) and Yobe (26 September)",
  "OCHA Nigeria Situation Report (7 Oct 2024)","https://reliefweb.int/report/nigeria/nigeria-situation-report-7-oct-2024",
  "Cholera outbreak declared in Borno on 4 October",Q),
]
ITEMS_CDC = [
 ("CDC-I01","2025-07-24","OCHA (thresholds from INSIVUMEH forecasts)","Dry Corridor framework: Postrera trigger reached in Guatemala","forecast trigger","hazard","Chiquimula",
  "Forecasts of a severe lack of rainfall in Chiquimula for September to November 2025 reached the pre-agreed thresholds on 24 July",
  "Anticipation Hub: OCHA and its partners act to anticipate drought in Guatemala (1 Aug 2025)","https://www.anticipation-hub.org/news/ocha-and-its-partners-act-to-anticipate-drought-in-guatemala",
  "forecasts predicting a severe lack of rainfall during the September–November 2025 season",Q),
 ("CDC-I02","2026-02-27","MSPAS (Directorate of Epidemiology)","Weekly epidemiological report on acute malnutrition, early 2026","nutrition needs","nutrition-needs","Guatemala",
  "Cumulative cases of acute malnutrition in children under five up 21% on the same weeks of 2025",
  "SIINSAN: MSPAS epidemiological report on acute malnutrition (uploaded 27 Feb 2026)","https://apps.siinsan.gob.gt/salasituacional/archivos_subidos/20267EPI_27_2_2026_11_38_29.pdf",
  "Se reporta un incremento de casos del 21.03% en los casos acumulados de desnutrición aguda total",Q),
 ("CDC-I03","2026-03-05","OCHA Centre for Humanitarian Data (ECMWF SEAS5)","Dry Corridor framework: Primera triggers reached in Guatemala, Honduras and El Salvador","forecast trigger","hazard","Guatemala, Honduras, El Salvador",
  "Seasonal forecasts for May to August crossed the pre-agreed drought thresholds in all three countries",
  "WFP: Anticipatory Action Activation, Guatemala, El Salvador, Honduras and Nicaragua (March 2026)","https://docs.wfp.org/api/documents/WFP-0000172660/download",
  "On 5 March, the region’s drought triggers were officially activated",Q),
 ("CDC-I04","2026-03","NOAA (cited by WFP)","ENSO outlook, March 2026","ENSO outlook","hazard","global",
  "62% chance that El Niño emerges between June and August 2026",
  "WFP: Anticipatory Action Activation, Guatemala, El Salvador, Honduras and Nicaragua (March 2026)","https://docs.wfp.org/api/documents/WFP-0000172660/download",
  "El Niño is likely to emerge between June–August 2026 (62% probability)",Q),
 ("CDC-I05","2026-05","IPC (cited by WFP)","IPC acute food insecurity projection, Guatemala, February to April 2026","food security analysis","food-security","Guatemala",
  "Up to 3 million people in Guatemala (about 16%) projected in IPC Phase 3 or above for February to April 2026, nearly 250,000 in Phase 4",
  "WFP Guatemala Country Brief, April 2026","https://docs.wfp.org/api/documents/WFP-0000173708/download/",
  "",S),
 ("CDC-I06","2026-06-10","IPC Honduras","IPC acute food insecurity analysis, November 2025 to October 2026","food security analysis","food-security","Honduras",
  "1.8 million people (18%) projected in IPC Phase 3 or above through October 2026; El Paraíso and Francisco Morazán among five departments expected to deteriorate",
  "UNICEF Latin America and Caribbean: Humanitarian Situation Report No. 1, El Niño (11 Jun to 18 Sep 2026)","https://www.unicef.org/media/184596/file/UNICEF-Latin-America-and-Caribbean-Region-Humanitarian-Situation-Report-No.1-(El-Ni%C3%B1o-Multi-Country-Preparedness-and-Response),18-September-2026.pdf",
  "",S),
 ("CDC-I07","2026-06-11","NOAA","El Niño conditions declared","ENSO declaration","hazard","global",
  "El Niño conditions declared, expected to reach very strong intensity between November 2026 and January 2027",
  "UNICEF Latin America and Caribbean: Humanitarian Situation Report No. 1, El Niño (11 Jun to 18 Sep 2026)","https://www.unicef.org/media/184596/file/UNICEF-Latin-America-and-Caribbean-Region-Humanitarian-Situation-Report-No.1-(El-Ni%C3%B1o-Multi-Country-Preparedness-and-Response),18-September-2026.pdf",
  "On 11 June 2026, the National Oceanic and Atmospheric Administration (NOAA) declared El Niño conditions",Q),
 ("CDC-I08","2026-06-23","SESAN","Statement on acute malnutrition cases, 2026","nutrition needs","nutrition-needs","Guatemala",
  "Cumulative acute malnutrition cases in 2026 below the same period of earlier years",
  "AGN: Sesan identifica menos casos acumulados de desnutrición aguda que en años anteriores (23 Jun 2026)","https://agn.gt/sesan-identifica-menos-casos-acumulados-de-desnutricion-aguda-que-en-anos-anteriores/",
  "durante 2026 se ha registrado una disminución en los casos acumulados de desnutrición aguda",Q),
 ("CDC-I09","2026-08-19","COPECO","Drought alert bulletin: red alert for 75 municipalities","impact report","impact","Honduras",
  "Red alert in 75 municipalities, yellow in 71, green in 88, in force from 18 August for 120 days",
  "El Heraldo: Declaran alerta roja para 75 municipios en Honduras por sequía (19 Aug 2026)","https://www.elheraldo.hn/honduras/declaran-alerta-roja-75-municipios-honduras-sequia-fenonemo-el-nino-AA31759485",
  "declaró en las últimas horas estado de alerta roja para 75 municipios",Q),
 ("CDC-I10","2026-08-26","COPECO","Drought alert raised to 103 municipalities","impact report","impact","Honduras",
  "Red alert extended to 103 of 298 municipalities (28 added); 82 on yellow and 48 on green alert",
  "La Tribuna: Copeco eleva a 103 los municipios en alerta roja por sequía (26 Aug 2026)","https://www.latribuna.hn/2026/08/26/copeco-eleva-a-103-los-municipios-en-alerta-roja-por-sequia/",
  "103 de los 298 municipios de Honduras permanecen en el nivel máximo de alerta por sequía",Q),
 ("CDC-I11","2026-09","Guatemala Humanitarian Country Team (reported by UNICEF)","Joint preliminary analysis of drought impacts","nutrition needs","nutrition-needs","Guatemala, 70 municipalities",
  "209,965 children under five at risk of acute malnutrition in 70 climate-vulnerable municipalities, well above early-2026 projections",
  "UNICEF Latin America and Caribbean: Humanitarian Situation Report No. 1, El Niño (11 Jun to 18 Sep 2026)","https://www.unicef.org/media/184596/file/UNICEF-Latin-America-and-Caribbean-Region-Humanitarian-Situation-Report-No.1-(El-Ni%C3%B1o-Multi-Country-Preparedness-and-Response),18-September-2026.pdf",
  "An estimated 209,965 children under five across 70 climate-vulnerable municipalities",Q),
 ("CDC-I12","2026-09-28","UNICEF","Honduras: acute malnutrition caseloads in drought-affected municipalities","nutrition needs","nutrition-needs","Honduras, three municipalities",
  "Three municipalities report more acute malnutrition than in previous years (around 5% global acute malnutrition)",
  "UNICEF Latin America and Caribbean: Humanitarian Situation Report No. 1, El Niño (11 Jun to 18 Sep 2026)","https://www.unicef.org/media/184596/file/UNICEF-Latin-America-and-Caribbean-Region-Humanitarian-Situation-Report-No.1-(El-Ni%C3%B1o-Multi-Country-Preparedness-and-Response),18-September-2026.pdf",
  "three municipalities declared an increased caseload of acute malnutrition compared to previous years",Q),
]
ITEMS_YEM = [
 ("YEM-I01","2017-11-15","Save the Children (no source named)","Estimate of children needing treatment for severe acute malnutrition in 2017","nutrition needs","nutrition-needs","Yemen",
  "Almost 400,000 children need treatment for severe acute malnutrition this year; half will likely go without it",
  "Save the Children US: Yemen, hunger and disease could kill at least 50,000 children this year (15 Nov 2017)","https://savethechildren.org/us/charity-stories/yemen-aid-block",
  "Save the Children is warning half of these children will likely go without treatment.",Q),
 ("YEM-I02","2017-10","FEWS NET","Yemen Food Security Outlook, October 2017 to May 2018","food security outlook","food-security","Yemen",
  "In a worst case where access to Al Hudaydah and Salif is significantly limited for a long period, Famine (IPC Phase 5) is likely",
  "FEWS NET: Yemen Food Security Outlook, October 2017","https://fews.net/middle-east-and-asia/yemen/food-security-outlook/october-2017",
  "particularly to Al Hudaydah and Salif, is significantly limited over a prolonged period",Q),
 ("YEM-I03","2017-11-07","OCHA","Geneva press briefing on the closure","impact report","impact","Yemen",
  "Humanitarian flights on hold; ships told to leave Al Hudaydah and Saleef; fuel prices up to 60% higher overnight, cooking gas up to 100%",
  "UN News: 'Catastrophic' humanitarian blockade in Yemen putting millions at risk, UN warns (7 Nov 2017)","https://news.un.org/en/story/2017/11/570122",
  "fuel prices jumping up to 60 per cent overnight",Q),
 ("YEM-I04","2017-11-11","OCHA (reported by ACAPS)","Situation figures, 11 November","impact report","food-security","Yemen",
  "WFP holds about 200,000 tonnes of food stocks in the country; trucked water in Sanaa up 133% since the closure",
  "ACAPS: Yemen, sea, air and land embargo, short note (15 Nov 2017)","https://www.acaps.org/sites/acaps/files/slides/files/20171115_acaps_short_note_yemen_sea_air_and_land_embargo_0.pdf",
  "the price of trucked water in Sana’a has increased by 133% since the blockade began",Q),
 ("YEM-I05","2017-11-15","WFP (VAM)","Yemen Market Watch, issue 18 (October and first half of November 2017)","market monitoring","food-security","Yemen",
  "Fuel prices doubled and food prices up 20 to 80% on the pre-crisis level in the first half of November",
  "WFP: Yemen market monitoring bulletin, issue 18","https://docs.wfp.org/api/documents/WFP-0000039566/download",
  "",S),
 ("YEM-I06","2017-11-20","OCHA","Yemen Humanitarian Bulletin, Issue 29","impact report","impact","Yemen",
  "Nearly half a million tonnes of food and fuel on 29 vessels kept out by 15 November; 150,000 malnourished children could die if new supplies fail to arrive",
  "OCHA: Yemen Humanitarian Bulletin, Issue 29 (20 Nov 2017)","https://reliefweb.int/report/yemen/yemen-humanitarian-bulletin-issue-29-20-november-2017-enar",
  "the blockade had prevented almost half a million MT of food and fuel on 29 vessels from reaching Yemen",Q),
 ("YEM-I07","2017-11-20","FEWS NET","Food Security Alert, 20 November 2017","food security alert","food-security","Yemen",
  "Famine likely in many areas within three to four months if the blockade continues, even with Aden open",
  "UN News: Yemen's Sana'a airport opens after blockade (27 Nov 2017), citing OCHA","https://news.un.org/en/story/2017/11/637412-yemens-sanaa-airport-opens-after-blockade-unicef-says-vaccine-delivery-cannot",
  "many areas of Yemen are likely to experience famine within three to four months",Q),
 ("YEM-I08","2017-11-24","Save the Children","Estimate of new severe acute malnutrition cases","nutrition needs","nutrition-needs","Yemen",
  "About 20,000 new cases of severe acute malnutrition among children under five each month",
  "Save the Children UK: Yemen, 600 new cases of starving children every day (24 Nov 2017)","https://www.savethechildren.org.uk/news/media-centre/press-releases/yemen--600-new-cases-of-starving-children-every-day",
  "an estimated 20,000 new cases of severely malnourished children aged under-5 every month",Q),
]
ITEMS_SSD = [
 ("SSD-I01","2023-11-06","WFP","Projection of child malnutrition in 2024","nutrition needs","nutrition-baseline","South Sudan",
  "More than 1.6 million children under five at risk of malnutrition in 2024, mainly because of flooding",
  "Africanews: South Sudan, 1.6 million children at risk of malnutrition in 2024, UN (6 Nov 2023)","https://www.africanews.com/2023/11/06/south-sudan-16-million-children-at-risk-of-malnutrition-in-2024-un/",
  "More than 1.6 million children under the age of five are expected to suffer from malnutrition in 2024",Q),
 ("SSD-I02","2024-06","REACH","Alert: forecasted floods threaten to accelerate public health crisis","flood outlook","hazard","South Sudan",
  "Another major flood likely in the second half of 2024; planning scenario of more than three million people affected",
  "REACH: South Sudan major flooding alert (June 2024)","https://repository.impact-initiatives.org/document/impact/15019c08/REACH-South-Sudan_Major-Flooding-Alert_June-2024-1.pdf",
  "Another major flood event is likely to occur in South Sudan over the second half of 2024",Q),
 ("SSD-I03","2024-06","WFP (citing Uganda and Nile basin data)","Flood outlook in the June country brief","flood outlook","hazard","South Sudan",
  "Record Lake Victoria levels forced Uganda to release dam water, raising Nile flow; up to 3.3 million people could be affected",
  "WFP South Sudan Country Brief, June 2024","https://docs.wfp.org/api/documents/WFP-0000160578/download",
  "Record water levels in Lake Victoria have necessitated the Ugandan Government to release water in dams",Q),
 ("SSD-I04","2024-07-09","FEWS NET","Flood analysis and risk of famine, June 2024 to January 2025","food security alert","food-security","South Sudan",
  "Massive floods will contribute to a risk of famine; flooded area could exceed 65,000 square kilometres",
  "Save the Children: South Sudan on the brink of famine as it braces for worst floods in 60 years (10 Jul 2024)","https://www.savethechildren.org/us/about-us/media-and-news/2024-press-releases/south-sudan-brink-famine-it-braces-worst-floods-60",
  "",S),
 ("SSD-I05","2024-08-29","OCHA","Flooding Situation Flash Update No. 1","impact report","impact","South Sudan",
  "472,000 people affected in 26 of 78 counties",
  "OCHA: South Sudan Flooding Situation Flash Update No. 1 (29 Aug 2024)","https://reliefweb.int/report/south-sudan/south-sudan-flooding-situation-flash-update-no-1-29-august-2024",
  "As of 29 August, floods have affected 472,000 people across 26 of South Sudan's 78 counties.",Q),
 ("SSD-I06","2024-09-12","OCHA","Floods Snapshot, 12 September","impact report","impact","South Sudan",
  "735,000 people affected and 65,000 displaced in 38 counties and Abyei",
  "OCHA: South Sudan Floods Snapshot (as of 12 September 2024)","https://reliefweb.int/report/south-sudan/south-sudan-floods-snapshot-12-september-2024",
  "Approximately 65,000 people have been displaced by the floods.",Q),
 ("SSD-I07","2024-10-28","Ministry of Health (reported by UNICEF)","Cholera outbreak declared in Renk","outbreak declaration","impact","Upper Nile",
  "Cholera outbreak declared in Renk County, Upper Nile State",
  "UNICEF South Sudan Humanitarian Situation Report No. 10 (1 to 31 Oct 2024)","https://reliefweb.int/report/south-sudan/unicef-south-sudan-humanitarian-situation-report-no-10-1-31-october-2024",
  "On 28 October, the Ministry of Health officially declared a cholera outbreak in Renk county, Upper Nile State.",Q),
 ("SSD-I08","2024-10-31","OCHA","Humanitarian Snapshot, October 2024","impact report","impact","South Sudan",
  "About 1.4 million people affected by floods",
  "OCHA: South Sudan Humanitarian Snapshot (October 2024)","https://reliefweb.int/report/south-sudan/south-sudan-humanitarian-snapshot-october-2024",
  "about 1.4 million flood-affected people across the country",Q),
 ("SSD-I09","2024-11-21","Save the Children (citing IPC)","Projection of acute malnutrition to mid-2025","nutrition needs","nutrition-needs","South Sudan",
  "Children facing acute malnutrition likely to rise by nearly 30% by mid-2025",
  "Save the Children: South Sudan, conflict and flooding fuels food crisis with 30% more children to face malnutrition (21 Nov 2024)","https://www.savethechildren.net/news/south-sudan-conflict-and-flooding-fuels-food-crisis-30-more-children-face-malnutrition",
  "The number of children facing acute malnutrition in South Sudan is likely to rise by nearly 30% by mid-2025",Q),
]
ALL_ITEMS = ITEMS + ITEMS_HTI + ITEMS_NGA + ITEMS_CDC + ITEMS_YEM + ITEMS_SSD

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
 "HTI-24LS-03": {"HTI-I03": "cited"},
 "HTI-24LS-12": {"HTI-I04": "cited", "HTI-I03": "cited generically"},
 "HTI-24LS-13": {"HTI-I04": "cited", "HTI-I03": "cited generically"},
 "HTI-24LS-15": {"HTI-I04": "cited", "HTI-I03": "cited"},
 "HTI-24LS-18": {"HTI-I01": "cited generically"},
 "HTI-24LS-26": {"HTI-I03": "cited"},
 "HTI-24LS-36": {"HTI-I03": "cited"},
 "NGA-MF24-02": {"NGA-I01": "cited generically"},
 "SSD-FL24-03": {"SSD-I04": "cited"},
 "SSD-FL24-05": {"SSD-I03": "cited generically"},
 "YEM-BL17-08": {"YEM-I07": "cited"},
 "YEM-BL17-05": {"YEM-I01": "cited"},
 "CDC-DR26-01": {"CDC-I01": "cited"},
 "CDC-DR26-02": {"CDC-I01": "cited"},
 "CDC-DR26-04": {"CDC-I03": "cited"},
 "CDC-DR26-05": {"CDC-I03": "cited"},
 "CDC-DR26-06": {"CDC-I03": "cited"},
 "CDC-DR26-07": {"CDC-I03": "cited", "CDC-I04": "cited"},
 "CDC-DR26-16": {"CDC-I06": "cited generically"},
 "CDC-DR26-21": {"CDC-I05": "cited generically"},
}
NUTRITION_TOPICS = {"nutrition-baseline", "nutrition-supply", "nutrition-needs"}

def relevant(dec, topic):
    nut = dec["choice_group"] == "Nutrition" or dec["nutrition_link"] in ("treatment", "prevention", "treatment (referral)")
    consumption = "consumption" in str(dec["response_level1"]) or dec["choice_group"] in ("Cash or voucher", "Food in kind")
    if topic in ("prior-shock", "displacement"):
        return True
    if topic == "food-security":
        return dec["choice_group"] != "Logistics and access"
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
        decs = list(csv.DictReader(f))
    with open("data/info_items.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["info_id","case","issued","issuer","product","info_type","topic","area","reading","source_title","source_url","passage","passage_status"])
        for it in ALL_ITEMS:
            w.writerow([it[0], {"HTI": "Haiti", "PHL": "Philippines", "NGA": "Nigeria", "CDC": "Dry Corridor", "YEM": "Yemen", "SSD": "South Sudan"}[it[0][:3]]] + list(it[1:]))
    links = []
    for d in decs:
        e = d["entry_id"]; ds = d["decision_date"]
        a, b = (ds.split("/") + [ds])[:2] if "/" in ds else (ds, ds)
        for it in ALL_ITEMS:
            iid, issued, topic = it[0], it[1], it[5]
            if iid[:3] != e[:3]:
                continue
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
                        if topic not in NUTRITION_TOPICS:
                            continue
                        rel = "arrived after"
                else:
                    da, db = day(a), day(b)
                    if month_only(issued):
                        # item known only to a month
                        if issued < a[:7]:
                            rel = "available, not cited"
                        elif issued == a[:7]:
                            rel = "timing unclear"
                        else:
                            if topic not in NUTRITION_TOPICS:
                                continue
                            rel = "arrived after"
                    elif idate_end < da:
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
    j = json.load(open("data/mapdata.json"))
    keys = ["id","issued","issuer","product","type","topic","area","reading","title","url","passage","pstatus"]
    j["info"] = [dict(zip(keys, it)) for it in ALL_ITEMS]
    try:
        with open("data/acled_haiti_weekly.csv") as f:
            j["acled_hti"] = [{"w": r["week_start"], "n": int(r["events"]), "f": int(r["fatalities"])} for r in csv.DictReader(f)]
    except FileNotFoundError:
        pass
    for key, fn in (("acled_nga", "acled_borno_weekly.csv"), ("acled_yem", "acled_yemen_weekly.csv"), ("acled_ssd", "acled_ssd_weekly.csv")):
        try:
            with open(f"data/{fn}") as f:
                j[key] = [{"w": r["week_start"], "n": int(r["events"]), "f": int(r["fatalities"])} for r in csv.DictReader(f)]
        except FileNotFoundError:
            pass
    j["links"] = [{"e": e, "i": i, "r": r} for e, i, r in links]
    json.dump(j, open("data/mapdata.json", "w"), ensure_ascii=False, separators=(",", ":"))
    import os
    os.makedirs("site/data", exist_ok=True)
    cases = ("HTI", "PHL", "NGA", "CDC", "YEM", "SSD")
    for c in cases:
        json.dump(j[c], open(f"site/data/{c}.json", "w"), ensure_ascii=False, separators=(",", ":"))
    json.dump({k: v for k, v in j.items() if k not in cases}, open("site/data/common.json", "w"), ensure_ascii=False, separators=(",", ":"))
    from collections import Counter
    print(len(ALL_ITEMS), "items;", len(links), "links;", Counter(r for _, _, r in links))

if __name__ == "__main__":
    main()
