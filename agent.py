#!/usr/bin/env python3
"""
api.data.gov AI Assistant — powered by LM Studio
Multi-stage: LLM first searches the API catalog, then calls whatever it picks.
"""

import json
import os
import requests
from openai import OpenAI

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

LMSTUDIO_URL = os.environ.get("LMSTUDIO_URL", "http://localhost:1234/v1")
DATAGOV_KEY  = os.environ.get("DATAGOV_KEY", "")

if not DATAGOV_KEY:
    raise SystemExit("Error: DATAGOV_KEY not set. Copy .env.example to .env and add your api.data.gov key.")

client = OpenAI(base_url=LMSTUDIO_URL, api_key="lm-studio")

# ── API Catalog ────────────────────────────────────────────────────────────────
# The LLM browses this to decide what to call. Each entry describes an endpoint,
# its required/optional params, and example search values.

API_CATALOG = {

    # ── USDA ──────────────────────────────────────────────────────────────────
    "food_nutrition": {
        "agency": "USDA",
        "name": "FoodData Central — food search",
        "description": "Search any food or ingredient for calories, macros, vitamins, minerals.",
        "url": "https://api.nal.usda.gov/fdc/v1/foods/search",
        "params": {
            "query": "food name (required)",
            "pageSize": "number of results, default 5",
            "dataType": "optional filter: 'Foundation','SR Legacy','Branded','Survey (FNDDS)'",
        },
        "example": {"query": "salmon", "pageSize": 3},
        "response_hint": "returns foods[] with foodNutrients[] array",
    },
    "food_detail": {
        "agency": "USDA",
        "name": "FoodData Central — food detail by ID",
        "description": "Get full nutrient profile for a specific food by its FDC ID.",
        "url": "https://api.nal.usda.gov/fdc/v1/food/{fdcId}",
        "params": {
            "fdcId": "FDC ID from food search (in URL path)",
        },
        "example": {"fdcId": 171705},
        "response_hint": "full nutrient list for one food",
    },
    "ev_stations": {
        "agency": "NREL (Dept of Energy)",
        "name": "Alternative Fuel Stations — EV chargers",
        "description": "Find electric vehicle charging stations by location, ZIP, state, or city.",
        "url": "https://developer.nrel.gov/api/alt-fuel-stations/v1.json",
        "params": {
            "fuel_type": "ELEC for electric (required)",
            "location": "address, city, or ZIP (use instead of zip for broad search)",
            "zip": "ZIP code for precise location",
            "state": "2-letter state code, e.g. TX",
            "city": "city name",
            "radius": "search radius in miles, default 5",
            "limit": "max results, default 20",
            "status": "E for open/active stations",
            "ev_connector_types": "filter: CHADEMO, J1772, J1772COMBO, TESLA",
            "ev_network": "filter by network name, e.g. Tesla, ChargePoint",
        },
        "example": {"fuel_type": "ELEC", "state": "TX", "city": "Austin", "limit": 5, "status": "E"},
        "response_hint": "fuel_stations[] with address, ev_connector_types, ev_network, ev_level2_evse_num",
    },
    "alt_fuel_stations": {
        "agency": "NREL (Dept of Energy)",
        "name": "Alternative Fuel Stations — all fuel types",
        "description": "Find CNG, LPG, hydrogen, biodiesel, or ethanol stations.",
        "url": "https://developer.nrel.gov/api/alt-fuel-stations/v1.json",
        "params": {
            "fuel_type": "CNG, LPG, HY, BD, E85, LNG (required)",
            "state": "2-letter state code",
            "city": "city name",
            "zip": "ZIP code",
            "limit": "max results",
            "status": "E for open",
        },
        "example": {"fuel_type": "CNG", "state": "CA", "limit": 5},
        "response_hint": "fuel_stations[] list",
    },
    "solar_resource": {
        "agency": "NREL (Dept of Energy)",
        "name": "Solar Resource Data",
        "description": "Get annual average solar irradiance and wind speed for any lat/lon.",
        "url": "https://developer.nrel.gov/api/solar/solar_resource/v1.json",
        "params": {
            "lat": "latitude (required)",
            "lon": "longitude (required)",
        },
        "example": {"lat": 30.27, "lon": -97.74},
        "response_hint": "avg_dni, avg_ghi, avg_dhi in kWh/m2/day; avg_wind_speed",
    },
    "utility_rates": {
        "agency": "NREL (Dept of Energy)",
        "name": "Utility Rates",
        "description": "Get residential/commercial electricity and gas utility rates by location.",
        "url": "https://developer.nrel.gov/api/utility_rates/v3.json",
        "params": {
            "lat": "latitude (required)",
            "lon": "longitude (required)",
        },
        "example": {"lat": 30.27, "lon": -97.74},
        "response_hint": "outputs.residential, outputs.commercial in $/kWh",
    },
    "drug_adverse_events": {
        "agency": "FDA (openFDA)",
        "name": "Drug Adverse Event Reports (FAERS)",
        "description": "Search millions of FDA adverse event reports for any drug. Shows reported side effects and reactions.",
        "url": "https://api.fda.gov/drug/event.json",
        "params": {
            "search": "openFDA search query, e.g. 'patient.drug.openfda.generic_name:ibuprofen'",
            "limit": "number of reports, default 10",
            "count": "optional: field to count/aggregate, e.g. 'patient.reaction.reactionmeddrapt.exact'",
        },
        "example": {
            "search": "patient.drug.openfda.generic_name:metformin",
            "limit": 3,
        },
        "response_hint": "results[] with patient.drug[], patient.reaction[], serious flag",
    },
    "drug_labels": {
        "agency": "FDA (openFDA)",
        "name": "Drug Labels / Package Inserts",
        "description": "Look up official drug labeling: indications, warnings, dosage, contraindications.",
        "url": "https://api.fda.gov/drug/label.json",
        "params": {
            "search": "e.g. 'openfda.generic_name:aspirin' or 'openfda.brand_name:Tylenol'",
            "limit": "number of labels",
        },
        "example": {"search": "openfda.generic_name:aspirin", "limit": 1},
        "response_hint": "results[] with indications_and_usage, warnings, dosage_and_administration",
    },
    "drug_recalls": {
        "agency": "FDA (openFDA)",
        "name": "Drug Recall Enforcement Reports",
        "description": "Search FDA drug recall history. Shows reason, classification, recalling firm.",
        "url": "https://api.fda.gov/drug/enforcement.json",
        "params": {
            "search": "e.g. 'product_description:lisinopril' or 'recalling_firm:Pfizer'",
            "limit": "number of recalls",
        },
        "example": {"search": "product_description:lisinopril", "limit": 5},
        "response_hint": "results[] with recall_initiation_date, reason_for_recall, classification (Class I/II/III)",
    },
    "food_recalls": {
        "agency": "FDA (openFDA)",
        "name": "Food Recall Enforcement Reports",
        "description": "Search FDA food recall history. Good for checking if a product has been recalled.",
        "url": "https://api.fda.gov/food/enforcement.json",
        "params": {
            "search": "e.g. 'product_description:peanut butter' or 'recalling_firm:Kraft'",
            "limit": "number of recalls",
        },
        "example": {"search": "product_description:spinach", "limit": 5},
        "response_hint": "results[] with product_description, reason_for_recall, recall_initiation_date",
    },
    "device_recalls": {
        "agency": "FDA (openFDA)",
        "name": "Medical Device Recall Reports",
        "description": "Search FDA medical device recall history.",
        "url": "https://api.fda.gov/device/enforcement.json",
        "params": {
            "search": "e.g. 'product_description:pacemaker'",
            "limit": "number of recalls",
        },
        "example": {"search": "product_description:insulin pump", "limit": 5},
        "response_hint": "results[] with device name, reason, classification",
    },
    "device_adverse_events": {
        "agency": "FDA (openFDA)",
        "name": "Medical Device Adverse Event Reports (MAUDE)",
        "description": "Search FDA adverse event reports for medical devices.",
        "url": "https://api.fda.gov/device/event.json",
        "params": {
            "search": "e.g. 'device.generic_name:stent'",
            "limit": "number of reports",
        },
        "example": {"search": "device.generic_name:catheter", "limit": 3},
        "response_hint": "results[] with device info, adverse_event_flag, mdr_text",
    },
    "college_scorecard": {
        "agency": "Dept of Education",
        "name": "College Scorecard",
        "description": "Compare colleges: graduation rates, costs, median earnings, admission rates.",
        "url": "https://api.data.gov/ed/collegescorecard/v1/schools.json",
        "params": {
            "school.name": "school name search",
            "school.state": "2-letter state code",
            "fields": "comma-separated fields, e.g. 'school.name,latest.admissions.admission_rate.overall,latest.cost.tuition.in_state,latest.completion.completion_rate_4yr_150nt'",
            "per_page": "results per page, max 100",
        },
        "example": {
            "school.name": "MIT",
            "fields": "school.name,latest.admissions.admission_rate.overall,latest.cost.tuition.in_state",
        },
        "response_hint": "results[] with school metadata and latest stats",
    },
    "earthquakes": {
        "agency": "USGS",
        "name": "Earthquake Catalog",
        "description": "Search earthquake events by location, time, magnitude.",
        "url": "https://earthquake.usgs.gov/fdsnws/event/1/query",
        "params": {
            "format": "geojson (required)",
            "starttime": "ISO date, e.g. 2024-01-01",
            "endtime": "ISO date",
            "minmagnitude": "minimum magnitude, e.g. 4.0",
            "latitude": "center latitude for radius search",
            "longitude": "center longitude",
            "maxradiuskm": "search radius in km",
            "limit": "max results",
            "orderby": "time or magnitude",
        },
        "example": {"format": "geojson", "minmagnitude": 5.0, "limit": 5, "orderby": "time"},
        "note": "USGS API does NOT require an api_key",
        "response_hint": "features[] with magnitude, place, time",
    },

    # ── FDA (openFDA) — additional endpoints ──────────────────────────────────
    "drug_ndc": {
        "agency": "FDA (openFDA)",
        "name": "Drug NDC Directory",
        "description": "Look up drugs by National Drug Code. Find generic/brand names, manufacturer, dosage form, route.",
        "url": "https://api.fda.gov/drug/ndc.json",
        "params": {
            "search": "e.g. 'openfda.generic_name:metformin' or 'openfda.brand_name:Lipitor' or 'finished:true'",
            "limit": "number of results",
        },
        "example": {"search": "openfda.generic_name:metformin", "limit": 3},
        "response_hint": "results[] with generic_name, brand_name, dosage_form, route, marketing_status",
    },
    "drug_approvals": {
        "agency": "FDA (openFDA)",
        "name": "Drugs@FDA — Approved Drug Products",
        "description": "Search FDA-approved drug applications (NDAs, ANDAs, BLAs) since 1939.",
        "url": "https://api.fda.gov/drug/drugsfda.json",
        "params": {
            "search": "e.g. 'openfda.generic_name:aspirin' or 'sponsor_name:Pfizer'",
            "limit": "number of results",
        },
        "example": {"search": "openfda.generic_name:atorvastatin", "limit": 3},
        "response_hint": "results[] with application_number, sponsor_name, products[], submissions[]",
    },
    "drug_shortages": {
        "agency": "FDA (openFDA)",
        "name": "Drug Shortages",
        "description": "Current and historical drug shortage information.",
        "url": "https://api.fda.gov/drug/drugshortages.json",
        "params": {
            "search": "e.g. 'generic_name:amoxicillin'",
            "limit": "number of results",
        },
        "example": {"limit": 5},
        "response_hint": "results[] with generic_name, shortage_status, shortage_reason",
    },
    "food_adverse_events": {
        "agency": "FDA (openFDA)",
        "name": "Food/Cosmetic Adverse Events (CAERS)",
        "description": "FDA adverse event reports for foods, dietary supplements, and cosmetics.",
        "url": "https://api.fda.gov/food/event.json",
        "params": {
            "search": "e.g. 'products.name_brand:red+bull' or 'reactions.reaction_coded:vomiting'",
            "limit": "number of reports",
            "count": "field to aggregate, e.g. 'reactions.reaction_coded.exact'",
        },
        "example": {"search": "products.industry_name:Dietary+Supplement", "limit": 3},
        "response_hint": "results[] with products[], reactions[], outcomes[], consumer info",
    },
    "device_510k": {
        "agency": "FDA (openFDA)",
        "name": "Medical Device 510(k) Clearances",
        "description": "Search FDA 510(k) premarket notification clearances for medical devices.",
        "url": "https://api.fda.gov/device/510k.json",
        "params": {
            "search": "e.g. 'device_name:stent' or 'applicant:Medtronic' or 'decision_code:SESE'",
            "limit": "number of results",
        },
        "example": {"search": "device_name:pacemaker", "limit": 3},
        "response_hint": "results[] with device_name, applicant, decision_date, decision_description",
    },
    "device_pma": {
        "agency": "FDA (openFDA)",
        "name": "Medical Device PMA (Premarket Approval)",
        "description": "FDA scientific review approvals for Class III medical devices (high-risk).",
        "url": "https://api.fda.gov/device/pma.json",
        "params": {
            "search": "e.g. 'generic_name:defibrillator' or 'applicant:Abbott'",
            "limit": "number of results",
        },
        "example": {"search": "generic_name:implant", "limit": 3},
        "response_hint": "results[] with generic_name, trade_name, applicant, decision_date",
    },
    "device_classification": {
        "agency": "FDA (openFDA)",
        "name": "Medical Device Classification",
        "description": "FDA classification database for all medical device types with risk class and product codes.",
        "url": "https://api.fda.gov/device/classification.json",
        "params": {
            "search": "e.g. 'device_name:thermometer' or 'medical_specialty_description:Cardiovascular'",
            "limit": "number of results",
        },
        "example": {"search": "device_name:thermometer", "limit": 3},
        "response_hint": "results[] with device_name, device_class (I/II/III), product_code, regulation_number",
    },
    "device_udi": {
        "agency": "FDA (openFDA)",
        "name": "Unique Device Identifier (UDI) Database",
        "description": "Look up medical devices by brand name or UDI. Returns manufacturer, model, sterilization info.",
        "url": "https://api.fda.gov/device/udi.json",
        "params": {
            "search": "e.g. 'brand_name:pacemaker' or 'company_name:Medtronic'",
            "limit": "number of results",
        },
        "example": {"search": "brand_name:catheter", "limit": 3},
        "response_hint": "results[] with brand_name, version_or_model_number, company_name, device_count_in_base_package",
    },
    "tobacco_problems": {
        "agency": "FDA (openFDA)",
        "name": "Tobacco Product Problem Reports",
        "description": "Consumer reports of tobacco product problems: defects, contamination, adverse health effects.",
        "url": "https://api.fda.gov/tobacco/problem.json",
        "params": {
            "search": "e.g. 'reported_health_effects:headache' or 'nonstandard_tobacco_product_types:e-cigarette'",
            "limit": "number of reports",
            "count": "field to aggregate",
        },
        "example": {"limit": 3},
        "response_hint": "results[] with tobacco_products[], reported_health_effects[], date_submitted",
    },

    # ── National Park Service ─────────────────────────────────────────────────
    "nps_parks": {
        "agency": "National Park Service",
        "name": "NPS Parks",
        "description": "Search all 474 National Parks. Get descriptions, hours, fees, activities, contact info.",
        "url": "https://developer.nps.gov/api/v1/parks",
        "params": {
            "q": "keyword search",
            "parkCode": "comma-separated park codes, e.g. 'yose,grca'",
            "stateCode": "2-letter state code, e.g. 'CA'",
            "limit": "max results",
            "start": "pagination offset",
        },
        "example": {"stateCode": "CA", "limit": 5},
        "response_hint": "data[] with fullName, description, states, entranceFees[], operatingHours[], activities[]",
    },
    "nps_campgrounds": {
        "agency": "National Park Service",
        "name": "NPS Campgrounds",
        "description": "Find campgrounds in National Parks. Get reservations info, amenities, fees.",
        "url": "https://developer.nps.gov/api/v1/campgrounds",
        "params": {
            "parkCode": "park code, e.g. 'yose'",
            "stateCode": "2-letter state code",
            "q": "keyword search",
            "limit": "max results",
        },
        "example": {"parkCode": "yose", "limit": 5},
        "response_hint": "data[] with name, description, reservationInfo, amenities, fees[]",
    },
    "nps_alerts": {
        "agency": "National Park Service",
        "name": "NPS Alerts",
        "description": "Active alerts for National Parks: closures, hazards, information notices.",
        "url": "https://developer.nps.gov/api/v1/alerts",
        "params": {
            "parkCode": "park code",
            "stateCode": "state code",
            "q": "keyword",
            "limit": "max results",
        },
        "example": {"limit": 5},
        "response_hint": "data[] with title, description, category (Closure/Danger/Caution/Information), parkCode",
    },
    "nps_events": {
        "agency": "National Park Service",
        "name": "NPS Events",
        "description": "Upcoming events at National Parks: ranger programs, festivals, guided tours.",
        "url": "https://developer.nps.gov/api/v1/events",
        "params": {
            "parkCode": "park code",
            "stateCode": "state code",
            "q": "keyword search",
            "dateStart": "start date YYYY-MM-DD",
            "dateEnd": "end date",
            "limit": "max results",
        },
        "example": {"limit": 5, "q": "ranger"},
        "response_hint": "data[] with title, description, dates[], times[], location, category",
    },
    "nps_things_to_do": {
        "agency": "National Park Service",
        "name": "NPS Things To Do",
        "description": "Activities and experiences at National Parks: hiking, swimming, birdwatching, etc.",
        "url": "https://developer.nps.gov/api/v1/thingstodo",
        "params": {
            "parkCode": "park code",
            "stateCode": "state code",
            "q": "keyword search",
            "limit": "max results",
        },
        "example": {"q": "hiking", "limit": 5},
        "response_hint": "data[] with title, shortDescription, activities[], season, timeOfDay, duration",
    },
    "nps_visitor_centers": {
        "agency": "National Park Service",
        "name": "NPS Visitor Centers",
        "description": "Visitor center locations, hours, and amenities for National Parks.",
        "url": "https://developer.nps.gov/api/v1/visitorcenters",
        "params": {
            "parkCode": "park code",
            "stateCode": "state code",
            "limit": "max results",
        },
        "example": {"parkCode": "grca", "limit": 5},
        "response_hint": "data[] with name, description, directionsInfo, operatingHours[], addresses[]",
    },

    # ── FEC (Federal Election Commission) ─────────────────────────────────────
    "fec_candidates": {
        "agency": "FEC (Federal Election Commission)",
        "name": "FEC Candidates",
        "description": "Search federal election candidates (president, senate, house) with fundraising totals.",
        "url": "https://api.open.fec.gov/v1/candidates/",
        "params": {
            "name": "candidate name search",
            "office": "P (president), S (senate), H (house)",
            "state": "2-letter state code",
            "party": "DEM, REP, IND, etc.",
            "election_year": "e.g. 2024",
            "per_page": "results per page",
        },
        "example": {"office": "P", "election_year": 2024, "per_page": 5},
        "response_hint": "results[] with name, party, state, office, principal_committees[]",
    },
    "fec_committees": {
        "agency": "FEC (Federal Election Commission)",
        "name": "FEC Committees",
        "description": "Political committees, PACs, and Super PACs. Get filing info and financial summaries.",
        "url": "https://api.open.fec.gov/v1/committees/",
        "params": {
            "name": "committee name search",
            "committee_type": "e.g. P (presidential), S (senate), O (Super PAC)",
            "party": "DEM, REP",
            "state": "2-letter state",
            "per_page": "results per page",
        },
        "example": {"committee_type": "O", "per_page": 5},
        "response_hint": "results[] with name, committee_type, party, total_receipts, total_disbursements",
    },
    "fec_presidential_totals": {
        "agency": "FEC (Federal Election Commission)",
        "name": "FEC Presidential Campaign Totals",
        "description": "Financial totals for presidential campaigns: fundraising, spending, cash on hand.",
        "url": "https://api.open.fec.gov/v1/totals/presidential/",
        "params": {
            "cycle": "election cycle year, e.g. 2024",
            "per_page": "results per page",
        },
        "example": {"cycle": 2024, "per_page": 10},
        "response_hint": "results[] with candidate_name, party, receipts, disbursements, cash_on_hand_end_period",
    },
    "fec_elections": {
        "agency": "FEC (Federal Election Commission)",
        "name": "FEC Elections",
        "description": "Election results and candidate lists by office, state, and cycle.",
        "url": "https://api.open.fec.gov/v1/elections/",
        "params": {
            "office": "president, senate, house (required)",
            "cycle": "election year, e.g. 2024",
            "state": "2-letter state (required for senate/house)",
            "district": "house district number",
            "per_page": "results per page",
        },
        "example": {"office": "president", "cycle": 2024, "per_page": 5},
        "response_hint": "results[] with candidate_name, party, total_receipts, incumbent_challenge",
    },

    # ── Congress.gov ──────────────────────────────────────────────────────────
    "congress_bills": {
        "agency": "Congress.gov (Library of Congress)",
        "name": "Congressional Bills",
        "description": "Search bills in Congress: title, sponsor, status, latest action. Covers all bills since 1973.",
        "url": "https://api.congress.gov/v3/bill",
        "params": {
            "congress": "congress number, e.g. 118 (current)",
            "billType": "hr, s, hjres, sjres, hconres, sconres, hres, sres",
            "limit": "max results",
            "offset": "pagination",
            "format": "json (required)",
        },
        "example": {"congress": 118, "limit": 5, "format": "json"},
        "response_hint": "bills[] with number, title, originChamber, latestAction{actionDate, text}, url",
    },
    "congress_members": {
        "agency": "Congress.gov (Library of Congress)",
        "name": "Members of Congress",
        "description": "Current and historical members of Congress: name, party, state, terms served.",
        "url": "https://api.congress.gov/v3/member",
        "params": {
            "limit": "max results",
            "offset": "pagination",
            "format": "json (required)",
            "currentMember": "true to filter to current members only",
        },
        "example": {"limit": 5, "format": "json", "currentMember": "true"},
        "response_hint": "members[] with name, party, state, district, terms[]",
    },
    "congress_amendments": {
        "agency": "Congress.gov (Library of Congress)",
        "name": "Congressional Amendments",
        "description": "Amendments to bills in Congress.",
        "url": "https://api.congress.gov/v3/amendment",
        "params": {
            "congress": "congress number",
            "limit": "max results",
            "format": "json (required)",
        },
        "example": {"congress": 118, "limit": 5, "format": "json"},
        "response_hint": "amendments[] with number, type, congress, latestAction",
    },

    # ── NASA ──────────────────────────────────────────────────────────────────
    "nasa_apod": {
        "agency": "NASA",
        "name": "Astronomy Picture of the Day (APOD)",
        "description": "Daily NASA astronomy image with scientific explanation. Great for space facts.",
        "url": "https://api.nasa.gov/planetary/apod",
        "params": {
            "date": "specific date YYYY-MM-DD (optional, defaults to today)",
            "count": "number of random images to return (optional, 1-100)",
            "thumbs": "true to include video thumbnails",
        },
        "example": {"date": "2024-07-20"},
        "response_hint": "title, explanation, url (image URL), hdurl, date, media_type",
    },
    "nasa_neo": {
        "agency": "NASA",
        "name": "Near-Earth Object Web Service (NeoWs)",
        "description": "Track asteroids and comets approaching Earth. Get distances, sizes, hazard status.",
        "url": "https://api.nasa.gov/neo/rest/v1/feed",
        "params": {
            "start_date": "start date YYYY-MM-DD (required)",
            "end_date": "end date YYYY-MM-DD (max 7 days after start_date, required)",
        },
        "example": {"start_date": "2024-01-01", "end_date": "2024-01-03"},
        "response_hint": "element_count; near_earth_objects{} grouped by date with name, is_potentially_hazardous_asteroid, estimated_diameter_km, close_approach miss_distance_km",
    },
    "nasa_donki_flares": {
        "agency": "NASA",
        "name": "Space Weather: Solar Flares (DONKI)",
        "description": "Solar flare events from NASA's Space Weather Database. Covers X, M, C class flares.",
        "url": "https://api.nasa.gov/DONKI/FLR",
        "params": {
            "startDate": "start date YYYY-MM-DD",
            "endDate": "end date YYYY-MM-DD",
        },
        "example": {"startDate": "2024-01-01", "endDate": "2024-01-31"},
        "response_hint": "array of flares: flrID, beginTime, peakTime, endTime, classType (X/M/C), sourceLocation",
    },
    "nasa_donki_cme": {
        "agency": "NASA",
        "name": "Space Weather: Coronal Mass Ejections (DONKI)",
        "description": "Coronal Mass Ejection events — solar plasma ejections that can cause geomagnetic storms on Earth.",
        "url": "https://api.nasa.gov/DONKI/CME",
        "params": {
            "startDate": "start date YYYY-MM-DD",
            "endDate": "end date YYYY-MM-DD",
        },
        "example": {"startDate": "2024-01-01", "endDate": "2024-01-31"},
        "response_hint": "array of CMEs: activityID, startTime, sourceLocation, cmeAnalyses[]{speed, type, isMostAccurate}",
    },
    "nasa_insight_weather": {
        "agency": "NASA",
        "name": "InSight Mars Weather Service",
        "description": "Daily weather data from NASA's InSight Mars lander: temperature, wind speed, pressure by Martian sol.",
        "url": "https://api.nasa.gov/insight_weather/",
        "params": {
            "feedtype": "json (required)",
            "ver": "1.0 (required)",
        },
        "example": {"feedtype": "json", "ver": "1.0"},
        "response_hint": "sol_keys[] with recent sol numbers; each sol has AT{mn/mx/av} (air temp °C), HWS (wind speed m/s), PRE (pressure Pa), WD (wind direction)",
    },
    "nasa_images": {
        "agency": "NASA",
        "name": "NASA Image and Video Library",
        "description": "Search NASA's entire media archive: photos from Apollo, ISS, Mars rovers, Hubble, all missions.",
        "url": "https://images-api.nasa.gov/search",
        "params": {
            "q": "keyword search query (required)",
            "media_type": "image, video, or audio",
            "year_start": "filter from year, e.g. 2020",
            "year_end": "filter to year",
            "center": "NASA center code: JSC, JPL, KSC, GSFC, MSFC, ARC, LARC",
            "page_size": "results per page, max 100",
        },
        "example": {"q": "Apollo 11 moon landing", "media_type": "image", "page_size": 5},
        "note": "NASA Image Library does NOT require api_key",
        "response_hint": "collection.items[]{href, data[]{title, description, date_created, nasa_id, center}}",
    },

    # ── NHTSA (Dept of Transportation) ────────────────────────────────────────
    "nhtsa_complaints": {
        "agency": "NHTSA (Dept of Transportation)",
        "name": "Vehicle Safety Complaints",
        "description": "Consumer safety complaints filed with NHTSA for any vehicle make/model/year.",
        "url": "https://api.nhtsa.gov/complaints/complaintsByVehicle",
        "params": {
            "make": "vehicle make, e.g. Toyota (required)",
            "model": "vehicle model, e.g. Camry (required)",
            "modelYear": "4-digit year, e.g. 2020 (required)",
        },
        "example": {"make": "Toyota", "model": "Camry", "modelYear": 2020},
        "note": "NHTSA API does NOT require an api_key",
        "response_hint": "count, results[] with components, summary, dateOfIncident, crash (bool), fire (bool), numberOfInjuries",
    },
    "nhtsa_recalls": {
        "agency": "NHTSA (Dept of Transportation)",
        "name": "Vehicle Safety Recalls",
        "description": "Official NHTSA safety recalls for any vehicle. Find recall campaigns, defect descriptions, remedy.",
        "url": "https://api.nhtsa.gov/recalls/recallsByVehicle",
        "params": {
            "make": "vehicle make, e.g. Honda (required)",
            "model": "vehicle model, e.g. Accord (required)",
            "modelYear": "4-digit year, e.g. 2019 (required)",
        },
        "example": {"make": "Honda", "model": "Accord", "modelYear": 2019},
        "note": "NHTSA API does NOT require an api_key",
        "response_hint": "Count, results[] with NHTSACampaignNumber, Component, Summary, Remedy, ReportReceivedDate",
    },
    "nhtsa_safety_ratings": {
        "agency": "NHTSA (Dept of Transportation)",
        "name": "Vehicle Safety Ratings",
        "description": "NHTSA 5-Star Safety Ratings for vehicles. List available makes for a model year.",
        "url": "https://api.nhtsa.gov/SafetyRatings/modelyear/{modelYear}",
        "params": {
            "modelYear": "4-digit model year in URL path, e.g. 2023 (required)",
        },
        "example": {"modelYear": 2023},
        "note": "NHTSA API does NOT require an api_key",
        "response_hint": "Results[] with Make names for the given model year",
    },

    # ── Census Bureau ─────────────────────────────────────────────────────────
    "census_population": {
        "agency": "US Census Bureau",
        "name": "American Community Survey (ACS) Population & Demographics",
        "description": "Population, median income, education, housing data for any US state. Data from 2022 ACS 1-year survey.",
        "url": "https://api.census.gov/data/2022/acs/acs1",
        "params": {
            "get": "comma-separated variable codes (required). Common: NAME, B01001_001E=population, B19013_001E=median_income, B15003_022E=bachelors_degree, B25077_001E=median_home_value",
            "for": "geography scope: 'state:*' (all states), 'state:06' (California by FIPS code)",
        },
        "example": {"get": "NAME,B01001_001E,B19013_001E", "for": "state:*"},
        "note": "Census API does NOT require an api_key",
        "response_hint": "2D array: first row is column headers, remaining rows are data. Values are strings.",
    },

    # ── NIH / ClinicalTrials ──────────────────────────────────────────────────
    "clinical_trials": {
        "agency": "NIH / National Library of Medicine",
        "name": "ClinicalTrials.gov Studies",
        "description": "Search clinical trials worldwide: conditions being studied, drugs tested, recruitment status, phase.",
        "url": "https://clinicaltrials.gov/api/v2/studies",
        "params": {
            "query.cond": "condition or disease being studied, e.g. 'diabetes', 'breast cancer'",
            "query.intr": "intervention or drug, e.g. 'metformin', 'CAR-T'",
            "query.term": "general keyword search",
            "filter.overallStatus": "RECRUITING, COMPLETED, NOT_YET_RECRUITING, ACTIVE_NOT_RECRUITING",
            "filter.phase": "PHASE1, PHASE2, PHASE3, PHASE4",
            "pageSize": "results per page, max 1000",
            "format": "json (required)",
        },
        "example": {"query.cond": "diabetes", "filter.overallStatus": "RECRUITING", "pageSize": 5, "format": "json"},
        "note": "ClinicalTrials API does NOT require an api_key",
        "response_hint": "studies[]{protocolSection.identificationModule.nctId, briefTitle; statusModule.overallStatus; designModule.phases[]}",
    },

    # ── NASA (additional) ─────────────────────────────────────────────────────
    "nasa_epic": {
        "agency": "NASA",
        "name": "EPIC Earth Polychromatic Imaging Camera",
        "description": "Full-disk Earth images from DSCOVR spacecraft. Daily photos of the entire sunlit Earth.",
        "url": "https://api.nasa.gov/EPIC/api/natural/date/{date}",
        "params": {
            "date": "date in YYYY-MM-DD format (in URL path, required)",
        },
        "example": {"date": "2024-01-15"},
        "response_hint": "array of images: identifier, caption, image (filename), date, centroid_coordinates{lat,lon}. Image URL: https://epic.gsfc.nasa.gov/archive/natural/{yyyy}/{mm}/{dd}/png/{image}.png",
    },
    "nasa_exoplanets": {
        "agency": "NASA / CalTech IPAC",
        "name": "NASA Exoplanet Archive",
        "description": "Search confirmed exoplanets. Query by orbital period, star type, discovery method, planet radius.",
        "url": "https://exoplanetarchive.ipac.caltech.edu/TAP/sync",
        "params": {
            "query": "ADQL SQL-like query, e.g. 'select pl_name,hostname,pl_orbper,pl_rade from ps where pl_orbper < 10 order by pl_orbper asc' (required)",
            "format": "json (required)",
        },
        "example": {"query": "select pl_name,hostname,pl_orbper,pl_rade from ps where pl_orbper < 5 order by pl_orbper asc", "format": "json"},
        "note": "NASA Exoplanet Archive does NOT require api_key",
        "response_hint": "array of objects with pl_name (planet), hostname (star), pl_orbper (period days), pl_rade (radius in Earth radii)",
    },

    # ── NOAA / National Weather Service ───────────────────────────────────────
    "noaa_weather_point": {
        "agency": "NOAA / National Weather Service",
        "name": "NWS Weather Grid Lookup",
        "description": "Step 1 of weather forecast: convert lat/lon to NWS grid coordinates. Returns office, gridX, gridY needed for forecast calls.",
        "url": "https://api.weather.gov/points/{lat},{lon}",
        "params": {
            "lat": "latitude (in URL path, required)",
            "lon": "longitude (in URL path, required)",
        },
        "example": {"lat": 30.27, "lon": -97.74},
        "note": "NWS API does NOT require api_key",
        "response_hint": "properties.gridId (office code), properties.gridX, properties.gridY — use these in noaa_weather_forecast",
    },
    "noaa_weather_forecast": {
        "agency": "NOAA / National Weather Service",
        "name": "NWS 7-Day Weather Forecast",
        "description": "7-day weather forecast for any US location. Get gridId/gridX/gridY from noaa_weather_point first.",
        "url": "https://api.weather.gov/gridpoints/{office}/{gridX},{gridY}/forecast",
        "params": {
            "office": "NWS office code from noaa_weather_point, e.g. EWX (in URL path, required)",
            "gridX": "grid X coordinate from noaa_weather_point (in URL path, required)",
            "gridY": "grid Y coordinate from noaa_weather_point (in URL path, required)",
        },
        "example": {"office": "EWX", "gridX": 61, "gridY": 55},
        "note": "NWS API does NOT require api_key",
        "response_hint": "properties.periods[] with name (Tonight/Monday etc), temperature, temperatureUnit, windSpeed, windDirection, shortForecast, detailedForecast",
    },
    "noaa_weather_hourly": {
        "agency": "NOAA / National Weather Service",
        "name": "NWS Hourly Weather Forecast",
        "description": "Hour-by-hour forecast for any US location. Get gridId/gridX/gridY from noaa_weather_point first.",
        "url": "https://api.weather.gov/gridpoints/{office}/{gridX},{gridY}/forecast/hourly",
        "params": {
            "office": "NWS office code from noaa_weather_point (in URL path, required)",
            "gridX": "grid X from noaa_weather_point (in URL path, required)",
            "gridY": "grid Y from noaa_weather_point (in URL path, required)",
        },
        "example": {"office": "EWX", "gridX": 61, "gridY": 55},
        "note": "NWS API does NOT require api_key",
        "response_hint": "properties.periods[] with startTime, temperature(°F), windSpeed, windDirection, shortForecast — 156 hourly periods",
    },
    "noaa_weather_alerts": {
        "agency": "NOAA / National Weather Service",
        "name": "NWS Active Weather Alerts",
        "description": "Active weather alerts across the US: tornado warnings, flood watches, winter storm warnings, etc.",
        "url": "https://api.weather.gov/alerts/active",
        "params": {
            "area": "state code for state-specific alerts, e.g. TX (optional)",
            "status": "actual, exercise, system, test, draft (default: actual)",
            "message_type": "alert, update, cancel",
            "event": "alert event name, e.g. 'Tornado Warning'",
            "limit": "max results (default 500)",
        },
        "example": {"area": "TX", "status": "actual"},
        "note": "NWS API does NOT require api_key",
        "response_hint": "features[] with properties.event, .headline, .description, .severity, .urgency, .areaDesc, .effective, .expires",
    },
    "noaa_tides": {
        "agency": "NOAA / Center for Operational Oceanographic Products",
        "name": "Tides and Currents",
        "description": "Tide predictions, water levels, currents for NOAA coastal stations. Historical or future tides.",
        "url": "https://api.tidesandcurrents.noaa.gov/api/prod/datagetter",
        "params": {
            "begin_date": "start date YYYYMMDD (required)",
            "end_date": "end date YYYYMMDD (required)",
            "station": "NOAA station ID, e.g. 8638610 (Chesapeake Bay), 9414290 (San Francisco Bay) (required)",
            "product": "water_level, predictions, currents, air_temp, water_temp, wind (required)",
            "datum": "MLLW (mean lower low water), NAVD, MSL, MTL (default: MLLW)",
            "time_zone": "GMT, LST, LST/LDT",
            "units": "english (feet) or metric (meters)",
            "format": "json (required)",
        },
        "example": {"begin_date": "20240101", "end_date": "20240103", "station": "8638610", "product": "predictions", "datum": "MLLW", "time_zone": "GMT", "units": "english", "format": "json"},
        "note": "NOAA Tides API does NOT require api_key",
        "response_hint": "predictions[] or data[] with t (datetime), v (value in feet/meters); metadata with station name",
    },

    # ── USGS Water ────────────────────────────────────────────────────────────
    "usgs_streamflow": {
        "agency": "USGS",
        "name": "USGS Real-Time Streamflow / Water Levels",
        "description": "Real-time streamflow and gage height data from USGS monitoring stations across the US.",
        "url": "https://waterservices.usgs.gov/nwis/iv/",
        "params": {
            "format": "json (required)",
            "sites": "USGS site code, e.g. 09380000 (Colorado River at Lees Ferry) (required, or use stateCd)",
            "stateCd": "2-letter state code to get all sites in a state, e.g. TX",
            "parameterCd": "00060=streamflow (ft³/s), 00065=gage height (ft), 00010=water temp",
            "period": "time period: P1D (1 day), P7D (7 days), P1M (1 month)",
            "startDT": "start datetime ISO format, e.g. 2024-01-01",
            "endDT": "end datetime",
        },
        "example": {"format": "json", "sites": "09380000", "parameterCd": "00060", "period": "P1D"},
        "note": "USGS Water Services does NOT require api_key",
        "response_hint": "value.timeSeries[]{sourceInfo.siteName, variable.variableName, values[].value[]{value, dateTime}}",
    },
    "usgs_elevation": {
        "agency": "USGS",
        "name": "USGS National Elevation Point Query",
        "description": "Get the elevation in feet or meters for any lat/lon coordinate in the US.",
        "url": "https://epqs.nationalmap.gov/v1/json",
        "params": {
            "x": "longitude (required)",
            "y": "latitude (required)",
            "units": "Feet or Meters (required)",
            "wkid": "coordinate system, 4326 for WGS84 (default)",
            "includeDate": "true to include data date",
        },
        "example": {"x": -97.74, "y": 30.27, "units": "Feet"},
        "note": "USGS Elevation Service does NOT require api_key",
        "response_hint": "value (elevation as string), units",
    },

    # ── EPA ───────────────────────────────────────────────────────────────────
    "epa_tri_facilities": {
        "agency": "EPA",
        "name": "EPA Toxic Release Inventory (TRI) Facilities",
        "description": "Search facilities that report toxic chemical releases under EPA's Toxic Release Inventory program.",
        "url": "https://data.epa.gov/efservice/tri_facility/state_abbr/{state}/rows/0:{limit}/JSON",
        "params": {
            "state": "2-letter state abbreviation in URL path, e.g. TX (required)",
            "limit": "end row in URL path, e.g. 9 for 10 results (required)",
        },
        "example": {"state": "TX", "limit": 9},
        "note": "EPA Envirofacts does NOT require api_key",
        "response_hint": "array of facilities with FACILITY_NAME, CITY, STATE, ZIP, FRS_ID",
    },

    # ── EIA (Dept of Energy) ──────────────────────────────────────────────────
    "eia_electricity": {
        "agency": "EIA (Dept of Energy)",
        "name": "EIA Electricity Retail Sales",
        "description": "US electricity retail sales data: revenue, price, and sales by state and sector.",
        "url": "https://api.eia.gov/v2/electricity/retail-sales/data/",
        "params": {
            "frequency": "annual, quarterly, monthly (required)",
            "data[0]": "data field to return: revenue, price, sales, customers (required)",
            "facets[stateid][]": "filter by state code, e.g. TX, CA (optional)",
            "facets[sectorid][]": "filter by sector: ALL, RES (residential), COM (commercial), IND (industrial)",
            "length": "number of results to return",
            "start": "start period, e.g. 2020 for annual",
            "end": "end period",
        },
        "example": {"frequency": "annual", "data[0]": "revenue", "facets[stateid][]": "TX", "length": 5},
        "response_hint": "response.data[] with period, stateid, stateDescription, sectorid, revenue/price/sales value and units",
    },
    "eia_gasoline": {
        "agency": "EIA (Dept of Energy)",
        "name": "EIA Gasoline and Diesel Retail Prices",
        "description": "Weekly US retail gasoline and diesel fuel prices by region.",
        "url": "https://api.eia.gov/v2/petroleum/pri/gnd/data/",
        "params": {
            "frequency": "weekly (required)",
            "data[0]": "value (required)",
            "facets[duoarea][]": "area: US (national), R10 (East Coast), R20 (Midwest), R30 (Gulf Coast), R40 (Rocky Mtn), R50 (West Coast)",
            "facets[product][]": "product code: EPD2D (diesel), EPMRU (regular unleaded), EPMM (midgrade), EPMP (premium)",
            "length": "number of weeks to return",
        },
        "example": {"frequency": "weekly", "data[0]": "value", "length": 10},
        "response_hint": "response.data[] with period (date), duoarea, product, value ($/gallon), series-description",
    },

    # ── BLS (Bureau of Labor Statistics) ─────────────────────────────────────
    "bls_cpi": {
        "agency": "BLS (Dept of Labor)",
        "name": "BLS Consumer Price Index (CPI)",
        "description": "Monthly Consumer Price Index — measures inflation for all urban consumers (CPI-U). Series CUUR0000SA0.",
        "url": "https://api.bls.gov/publicAPI/v1/timeseries/data/CUUR0000SA0",
        "params": {},
        "example": {},
        "note": "BLS API does NOT require api_key (no params needed — returns latest ~3 years)",
        "response_hint": "Results.series[0].data[] with year, period (M01-M12), periodName, value (index, 1982-84=100)",
    },
    "bls_unemployment": {
        "agency": "BLS (Dept of Labor)",
        "name": "BLS Unemployment Rate",
        "description": "Monthly national unemployment rate (seasonally adjusted). Series LNS14000000.",
        "url": "https://api.bls.gov/publicAPI/v1/timeseries/data/LNS14000000",
        "params": {},
        "example": {},
        "note": "BLS API does NOT require api_key",
        "response_hint": "Results.series[0].data[] with year, period, value (unemployment rate as percent)",
    },
    "bls_employment": {
        "agency": "BLS (Dept of Labor)",
        "name": "BLS Total Nonfarm Payroll Employment",
        "description": "Monthly total nonfarm payroll employment in thousands (seasonally adjusted). Series CES0000000001.",
        "url": "https://api.bls.gov/publicAPI/v1/timeseries/data/CES0000000001",
        "params": {},
        "example": {},
        "note": "BLS API does NOT require api_key",
        "response_hint": "Results.series[0].data[] with year, period, value (total employed, thousands)",
    },

    # ── SEC EDGAR ─────────────────────────────────────────────────────────────
    "sec_company_filings": {
        "agency": "SEC (Securities and Exchange Commission)",
        "name": "SEC EDGAR Company Filing History",
        "description": "All SEC filings for any public company: 10-K, 10-Q, 8-K, proxy statements. Look up by CIK number.",
        "url": "https://data.sec.gov/submissions/CIK{cik}.json",
        "params": {
            "cik": "10-digit CIK number padded with zeros (in URL path). Apple=0000320193, Microsoft=0000789019, Tesla=0001318605 (required)",
        },
        "example": {"cik": "0000320193"},
        "note": "SEC EDGAR does NOT require api_key — sends User-Agent header automatically",
        "response_hint": "name, cik, sic, sicDescription, tickers[], exchanges[]; filings.recent{form[], filingDate[], primaryDocument[]}",
    },
    "sec_company_facts": {
        "agency": "SEC (Securities and Exchange Commission)",
        "name": "SEC EDGAR Company Financial Facts (XBRL)",
        "description": "All XBRL financial data for a public company: revenue, assets, liabilities, EPS, shares outstanding — full history.",
        "url": "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json",
        "params": {
            "cik": "10-digit CIK padded with zeros (in URL path). Apple=0000320193, Tesla=0001318605 (required)",
        },
        "example": {"cik": "0000320193"},
        "note": "SEC EDGAR does NOT require api_key — sends User-Agent header automatically",
        "response_hint": "facts.us-gaap{} with financial concepts: Revenues, Assets, NetIncomeLoss, etc. Each has units.USD[]{end, val, form, filed}",
    },

    # ── FDIC Bank Data ────────────────────────────────────────────────────────
    "fdic_banks": {
        "agency": "FDIC (Federal Deposit Insurance Corporation)",
        "name": "FDIC Bank Institutions",
        "description": "Search all FDIC-insured banks and credit unions: assets, location, charter type, establishment date.",
        "url": "https://banks.data.fdic.gov/api/institutions",
        "params": {
            "search": "search by bank name",
            "filters": "field filter, e.g. 'STALP:TX AND ACTIVE:1' for active TX banks",
            "fields": "comma-separated fields: NAME, CITY, STNAME, STALP, ASSET, ESTYMD, CERT, ACTIVE",
            "sort_by": "field to sort by, e.g. ASSET",
            "sort_order": "ASC or DESC",
            "limit": "max results (default 10, max 10000)",
        },
        "example": {"filters": "STALP:TX AND ACTIVE:1", "fields": "NAME,CITY,STNAME,ASSET,ESTYMD", "sort_by": "ASSET", "sort_order": "DESC", "limit": 5},
        "note": "FDIC BankFind does NOT require api_key",
        "response_hint": "data[]{data{NAME, CITY, STNAME, ASSET (thousands), ESTYMD (est. date), CERT (cert number)}}",
    },
    "fdic_failures": {
        "agency": "FDIC (Federal Deposit Insurance Corporation)",
        "name": "FDIC Failed Banks",
        "description": "History of all FDIC bank failures since 1934: 4,000+ closures with resolution type and cost to deposit insurance fund.",
        "url": "https://banks.data.fdic.gov/api/failures",
        "params": {
            "filters": "e.g. 'FAILYR:2023' for failures in 2023, 'PSTALP:TX' for Texas failures",
            "fields": "NAME, CERT, SAVR (resolution type), RESDATE, QBFASSET (assets), COST, CITYST, FAILYR",
            "sort_by": "RESDATE (failure date) or QBFASSET",
            "sort_order": "DESC for most recent first",
            "limit": "max results",
        },
        "example": {"sort_by": "RESDATE", "sort_order": "DESC", "fields": "NAME,CITYST,FAILYR,RESDATE,QBFASSET,SAVR", "limit": 10},
        "note": "FDIC BankFind does NOT require api_key",
        "response_hint": "data[]{data{NAME, CITYST, FAILYR, RESDATE, QBFASSET (assets in thousands), SAVR (resolution type)}}; meta.total (all-time count)",
    },

    # ── Federal Register ──────────────────────────────────────────────────────
    "federal_register": {
        "agency": "Federal Register / National Archives",
        "name": "Federal Register Documents",
        "description": "Search federal rules, proposed rules, notices, and presidential documents published in the Federal Register.",
        "url": "https://www.federalregister.gov/api/v1/documents.json",
        "params": {
            "per_page": "results per page, max 1000",
            "order": "newest, oldest, relevance",
            "conditions[type][]": "RULE (final rules), PRORULE (proposed rules), NOTICE, PRESDOCU (presidential docs)",
            "conditions[agencies][]": "agency slug, e.g. 'environmental-protection-agency', 'federal-reserve-system'",
            "conditions[term]": "full-text search keyword",
            "conditions[publication_date][gte]": "published after date YYYY-MM-DD",
            "conditions[publication_date][lte]": "published before date YYYY-MM-DD",
        },
        "example": {"per_page": 5, "order": "newest", "conditions[type][]": "RULE", "conditions[agencies][]": "environmental-protection-agency"},
        "note": "Federal Register API does NOT require api_key",
        "response_hint": "count (total), results[] with title, type, agency_names[], publication_date, abstract, html_url, pdf_url",
    },

    # ── GovInfo (GPO) ─────────────────────────────────────────────────────────
    "govinfo_collections": {
        "agency": "GPO / GovInfo",
        "name": "GovInfo Document Collections",
        "description": "Browse all official US government publication collections: Federal Register, Code of Federal Regulations, Congressional Bills, Congressional Record, Public Laws, Supreme Court opinions.",
        "url": "https://api.govinfo.gov/collections",
        "params": {},
        "example": {},
        "response_hint": "collections[] with collectionCode (FR, CFR, BILLS, CREC, PLAW, USCODE, USCOURTS, BUDGET, GAOREPORTS), collectionName, packageCount",
    },
    "govinfo_packages": {
        "agency": "GPO / GovInfo",
        "name": "GovInfo Published Documents by Date",
        "description": "Get government documents published in a date range. Find bills, regulations, court opinions by collection.",
        "url": "https://api.govinfo.gov/published/{dateStart}/{dateEnd}",
        "params": {
            "dateStart": "start date YYYY-MM-DD (in URL path, required)",
            "dateEnd": "end date YYYY-MM-DD (in URL path, required)",
            "collection": "collection code filter: FR, CFR, BILLS, CREC, PLAW, GAOREPORTS, USCOURTS",
            "pageSize": "results per page",
        },
        "example": {"dateStart": "2024-01-01", "dateEnd": "2024-01-07", "collection": "BILLS", "pageSize": 5},
        "response_hint": "packages[] with packageId, title, dateIssued, collectionCode, branch; use packageId in govinfo_package_detail",
    },

    # ── Smithsonian Institution ───────────────────────────────────────────────
    "smithsonian_search": {
        "agency": "Smithsonian Institution",
        "name": "Smithsonian Open Access Collections",
        "description": "Search 11 million objects across all Smithsonian museums: art, natural history, American history, air & space, zoo, and more.",
        "url": "https://api.si.edu/openaccess/api/v1.0/search",
        "params": {
            "q": "search query (required)",
            "rows": "results per page, max 100",
            "start": "pagination offset",
            "type": "edanmdm (museum objects), ead (archival finding aids)",
            "unit_code": "museum code: NASM (Air & Space), NMNH (Natural History), NMAH (American History), SAAM (American Art), NPG (Portrait Gallery), NZP (National Zoo)",
        },
        "example": {"q": "Wright Brothers airplane", "rows": 5, "unit_code": "NASM"},
        "response_hint": "response.rows[] with id, title, unitCode, type, url, content.freetext{physicalDescription, place, date}, thumbnail",
    },

    # ── GSA ───────────────────────────────────────────────────────────────────
    "gsa_perdiem": {
        "agency": "GSA (General Services Administration)",
        "name": "Federal Per Diem Rates",
        "description": "Official federal government per diem (lodging + meals) rates for travel to any US city or state.",
        "url": "https://api.gsa.gov/travel/perdiem/v2/rates/state/{state}/year/{year}",
        "params": {
            "state": "2-letter state abbreviation in URL path, e.g. TX (required)",
            "year": "fiscal year in URL path, e.g. 2024 (required)",
        },
        "example": {"state": "TX", "year": 2024},
        "response_hint": "rates[] with city, county, state, zip, lodging ($/night), meals (M&IE $/day), season start/end",
    },

    # ── NCBI / PubMed ─────────────────────────────────────────────────────────
    "pubmed_search": {
        "agency": "NIH / National Center for Biotechnology Information",
        "name": "PubMed Literature Search",
        "description": "Search 35+ million biomedical research articles in PubMed. Find studies on any disease, drug, or medical topic.",
        "url": "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi",
        "params": {
            "db": "database: pubmed (articles), pmc (full-text), gene, snp (required)",
            "term": "search query (required). Use [MeSH] for controlled terms, [Title] for title search. Examples: 'CRISPR therapy', 'COVID-19 vaccine efficacy[Title]'",
            "retmax": "max results to return (default 20)",
            "retmode": "json (required)",
            "datetype": "pdat (publication date) or edat",
            "mindate": "start date YYYY/MM/DD",
            "maxdate": "end date",
        },
        "example": {"db": "pubmed", "term": "CRISPR cancer therapy", "retmax": 5, "retmode": "json"},
        "note": "PubMed E-utilities does NOT require api_key (optional key increases rate limit)",
        "response_hint": "esearchresult{count (total hits), idlist[pmids]} — use PMIDs with pubmed_fetch to get article details",
    },
    "pubmed_fetch": {
        "agency": "NIH / National Center for Biotechnology Information",
        "name": "PubMed Article Details",
        "description": "Fetch full article details from PubMed by PMID: title, abstract, authors, journal, publication date.",
        "url": "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi",
        "params": {
            "db": "pubmed (required)",
            "id": "comma-separated PMIDs from pubmed_search, e.g. '38901234,38901235' (required)",
            "retmode": "json (required)",
        },
        "example": {"db": "pubmed", "id": "38901234,38012345", "retmode": "json"},
        "note": "PubMed E-utilities does NOT require api_key",
        "response_hint": "result{uid: {uid, pubdate, title, authors[], source (journal), volume, issue, pages, fulljournalname}}",
    },

    # ── FEC (additional) ──────────────────────────────────────────────────────
    "fec_contributions": {
        "agency": "FEC (Federal Election Commission)",
        "name": "FEC Individual Campaign Contributions (Schedule A)",
        "description": "Search itemized individual contributions to federal campaigns. Find who donated, how much, to which committee.",
        "url": "https://api.open.fec.gov/v1/schedules/schedule_a/",
        "params": {
            "two_year_transaction_period": "election cycle year, e.g. 2024 (required — must provide this or contributor_name or committee_id)",
            "contributor_name": "donor name search",
            "committee_id": "FEC committee ID",
            "contributor_state": "2-letter state of contributor",
            "min_date": "contribution date YYYY-MM-DD",
            "max_date": "end date",
            "min_amount": "minimum contribution amount",
            "max_amount": "maximum amount",
            "per_page": "results per page (max 100)",
            "sort": "-contribution_receipt_date (newest first) or contribution_receipt_amount",
        },
        "example": {"two_year_transaction_period": 2024, "contributor_state": "TX", "per_page": 5, "sort": "-contribution_receipt_date"},
        "response_hint": "results[] with contributor_name, contributor_city, contribution_receipt_amount, contribution_receipt_date, committee_id, candidate_id",
    },
    "fec_disbursements": {
        "agency": "FEC (Federal Election Commission)",
        "name": "FEC Campaign Disbursements (Schedule B)",
        "description": "Campaign spending records: where campaigns spend their money, on what, and to whom.",
        "url": "https://api.open.fec.gov/v1/schedules/schedule_b/",
        "params": {
            "committee_id": "FEC committee ID",
            "recipient_name": "payee name",
            "disbursement_description": "purpose/description keyword",
            "min_date": "date YYYY-MM-DD",
            "max_date": "end date",
            "per_page": "results per page",
            "sort": "-disbursement_date",
        },
        "example": {"disbursement_description": "advertising", "per_page": 5, "sort": "-disbursement_date"},
        "response_hint": "results[] with committee_id, recipient_name, disbursement_amount, disbursement_date, disbursement_description",
    },
    "fec_independent_expenditures": {
        "agency": "FEC (Federal Election Commission)",
        "name": "FEC Independent Expenditures (Schedule E)",
        "description": "Political spending not coordinated with campaigns (Super PACs, dark money). Shows support/oppose for candidates.",
        "url": "https://api.open.fec.gov/v1/schedules/schedule_e/",
        "params": {
            "candidate_id": "FEC candidate ID to filter by",
            "support_oppose_indicator": "S (support) or O (oppose)",
            "min_date": "date YYYY-MM-DD",
            "per_page": "results per page",
            "sort": "-expenditure_date",
        },
        "example": {"per_page": 5, "sort": "-expenditure_date"},
        "response_hint": "results[] with committee_name, candidate_name, expenditure_amount, expenditure_date, support_oppose_indicator, expenditure_description",
    },
    "fec_election_dates": {
        "agency": "FEC (Federal Election Commission)",
        "name": "FEC Election Dates and Filing Deadlines",
        "description": "Official federal election dates, primary dates, and FEC filing deadlines.",
        "url": "https://api.open.fec.gov/v1/election-dates/",
        "params": {
            "election_state": "2-letter state",
            "election_year": "4-digit year",
            "election_type_id": "P (primary), G (general), S (special)",
            "per_page": "results per page",
        },
        "example": {"election_year": 2024, "per_page": 10},
        "response_hint": "results[] with election_date, election_state, election_district, election_type_full, office_sought",
    },

    # ── Congress.gov (additional) ─────────────────────────────────────────────
    "congress_summaries": {
        "agency": "Congress.gov (Library of Congress)",
        "name": "Congressional Bill Summaries",
        "description": "Plain-language summaries of congressional bills written by CRS researchers.",
        "url": "https://api.congress.gov/v3/summaries",
        "params": {
            "congress": "congress number, e.g. 119",
            "billType": "hr, s, hjres, sjres",
            "fromDateTime": "updated after datetime, e.g. 2024-01-01T00:00:00Z",
            "toDateTime": "updated before datetime",
            "limit": "max results",
            "format": "json (required)",
        },
        "example": {"congress": 119, "limit": 5, "format": "json"},
        "response_hint": "summaries[] with actionDate, actionDesc, bill{number, type, title, originChamber}, text (summary text)",
    },
    "congress_committees": {
        "agency": "Congress.gov (Library of Congress)",
        "name": "Congressional Committees",
        "description": "House and Senate committees and subcommittees with membership and jurisdiction info.",
        "url": "https://api.congress.gov/v3/committee",
        "params": {
            "congress": "congress number",
            "chamber": "House or Senate",
            "limit": "max results",
            "format": "json (required)",
        },
        "example": {"congress": 119, "chamber": "Senate", "limit": 10, "format": "json"},
        "response_hint": "committees[] with name, chamber, committeeTypeCode (Standing/Select/Special/Joint), systemCode, subcommittees[], url",
    },
    "congress_hearings": {
        "agency": "Congress.gov (Library of Congress)",
        "name": "Congressional Committee Hearings",
        "description": "Congressional committee hearing records with chamber, date, and jacket number.",
        "url": "https://api.congress.gov/v3/hearing",
        "params": {
            "congress": "congress number",
            "chamber": "House or Senate",
            "limit": "max results",
            "format": "json (required)",
        },
        "example": {"congress": 119, "limit": 5, "format": "json"},
        "response_hint": "hearings[] with jacketNumber, title, chamber, congress, updateDate, url",
    },
    "congress_nominations": {
        "agency": "Congress.gov (Library of Congress)",
        "name": "Presidential Nominations",
        "description": "Presidential nominations sent to the Senate for confirmation: judges, cabinet officials, military officers.",
        "url": "https://api.congress.gov/v3/nomination",
        "params": {
            "congress": "congress number",
            "limit": "max results",
            "format": "json (required)",
        },
        "example": {"congress": 119, "limit": 5, "format": "json"},
        "response_hint": "nominations[] with citation, organization, nominationType{isMilitary}, receivedDate, latestAction{actionDate, text}, url",
    },
    "congress_treaties": {
        "agency": "Congress.gov (Library of Congress)",
        "name": "International Treaties",
        "description": "Treaties transmitted to the Senate for ratification: bilateral/multilateral agreements on trade, defense, environment, etc.",
        "url": "https://api.congress.gov/v3/treaty",
        "params": {
            "congress": "congress number",
            "limit": "max results",
            "format": "json (required)",
        },
        "example": {"congress": 119, "limit": 5, "format": "json"},
        "response_hint": "treaties[] with number, topic, transmittedDate, congressReceived, parts{count}, latestAction, url",
    },

    # ── NPS (additional) ──────────────────────────────────────────────────────
    "nps_articles": {
        "agency": "National Park Service",
        "name": "NPS Articles and Features",
        "description": "Educational articles about National Parks: history, wildlife, geology, culture — 19,000+ articles.",
        "url": "https://developer.nps.gov/api/v1/articles",
        "params": {
            "parkCode": "park code, e.g. grca, yose",
            "q": "keyword search",
            "limit": "max results",
            "start": "pagination offset",
        },
        "example": {"q": "geology", "limit": 5},
        "response_hint": "total, data[] with title, url, listingDescription, relatedParks[], tags[], latitude, longitude",
    },
    "nps_news": {
        "agency": "National Park Service",
        "name": "NPS News Releases",
        "description": "Official press releases from National Parks: trail openings, wildlife sightings, events, emergencies.",
        "url": "https://developer.nps.gov/api/v1/newsreleases",
        "params": {
            "parkCode": "park code",
            "q": "keyword search",
            "limit": "max results",
        },
        "example": {"limit": 5, "q": "trail"},
        "response_hint": "total, data[] with title, abstract, releaseDate, parkCode, url, relatedParks[]",
    },
    "nps_people": {
        "agency": "National Park Service",
        "name": "NPS Historical People",
        "description": "Historical figures, scientists, and notable people associated with National Parks.",
        "url": "https://developer.nps.gov/api/v1/people",
        "params": {
            "parkCode": "park code",
            "q": "name or keyword search",
            "limit": "max results",
        },
        "example": {"q": "Lincoln", "limit": 5},
        "response_hint": "total, data[] with firstName, lastName, title, listingDescription, relatedParks[], quickFacts[]",
    },
    "nps_places": {
        "agency": "National Park Service",
        "name": "NPS Places",
        "description": "Specific locations within National Parks: buildings, viewpoints, trailheads, passport stamp locations — 17,000+ places.",
        "url": "https://developer.nps.gov/api/v1/places",
        "params": {
            "parkCode": "park code",
            "q": "keyword search",
            "limit": "max results",
        },
        "example": {"parkCode": "grca", "limit": 5},
        "response_hint": "total, data[] with title, url, latitude, longitude, isPassportStampLocation, amenities[], quickFacts[]",
    },
    "nps_activities": {
        "agency": "National Park Service",
        "name": "NPS Activities",
        "description": "List all recreational activities available across National Parks: Hiking, Camping, Fishing, Stargazing, etc.",
        "url": "https://developer.nps.gov/api/v1/activities",
        "params": {
            "q": "activity keyword",
            "limit": "max results (40 total activities)",
        },
        "example": {"limit": 40},
        "response_hint": "total, data[] with id, name",
    },
    "nps_passes": {
        "agency": "National Park Service",
        "name": "NPS Fees and Passes",
        "description": "Per-park fee and pass information: entrance fees, America the Beautiful pass acceptance, parking fees.",
        "url": "https://developer.nps.gov/api/v1/feespasses",
        "params": {
            "parkCode": "park code",
            "stateCode": "2-letter state code",
            "limit": "max results",
        },
        "example": {"parkCode": "yose"},
        "response_hint": "total, data[] with parkCode, isFeeFreePark, isInteragencyPassAccepted, fees[], passes[], entranceFeeDescription",
    },

    # ── NHTSA vPIC (Vehicle Identification) ───────────────────────────────────
    "nhtsa_vpic_models": {
        "agency": "NHTSA (Dept of Transportation)",
        "name": "NHTSA vPIC — Vehicle Models by Make",
        "description": "Get all vehicle models for a given manufacturer from NHTSA's Vehicle Product Information Catalog.",
        "url": "https://vpic.nhtsa.dot.gov/api/vehicles/GetModelsForMake/{make}",
        "params": {
            "make": "vehicle manufacturer name (in URL path), e.g. Toyota, Ford, Honda (required)",
            "format": "json (required)",
        },
        "example": {"make": "Toyota", "format": "json"},
        "note": "NHTSA vPIC does NOT require api_key",
        "response_hint": "Results[] with Make_ID, Make_Name, Model_ID, Model_Name",
    },
    "nhtsa_vpic_decode": {
        "agency": "NHTSA (Dept of Transportation)",
        "name": "NHTSA vPIC — VIN Decoder",
        "description": "Decode a Vehicle Identification Number (VIN) to get make, model, year, engine, body type, country of manufacture.",
        "url": "https://vpic.nhtsa.dot.gov/api/vehicles/DecodeVin/{vin}",
        "params": {
            "vin": "17-character VIN (in URL path, required)",
            "format": "json (required)",
            "modelyear": "model year to narrow results (optional)",
        },
        "example": {"vin": "1HGBH41JXMN109186", "format": "json"},
        "note": "NHTSA vPIC does NOT require api_key",
        "response_hint": "Results[] with Variable (field name) and Value. Key fields: Make, Model, ModelYear, BodyClass, EngineCylinders, FuelTypePrimary, DriveType, GVWR",
    },

    # ── openFDA (additional) ──────────────────────────────────────────────────
    "animal_vet_adverse_events": {
        "agency": "FDA (openFDA)",
        "name": "Animal and Veterinary Adverse Event Reports",
        "description": "FDA adverse event reports for animal drugs, vaccines, and devices. Covers pets, livestock, and zoo animals.",
        "url": "https://api.fda.gov/animalandveterinary/event.json",
        "params": {
            "search": "e.g. 'animal.species:dog' or 'drug.brand_name:Heartgard' or 'reaction.veddra_term_name:death'",
            "limit": "number of reports",
            "count": "field to aggregate, e.g. 'animal.species.exact'",
        },
        "example": {"limit": 3},
        "response_hint": "results[] with animal{species, breed, gender, weight}, drug[], reaction[], outcome{medDRACode}",
    },

    # ── NREL (additional) ─────────────────────────────────────────────────────
    "pvwatts": {
        "agency": "NREL (Dept of Energy)",
        "name": "PVWatts — Solar Panel Output Calculator",
        "description": "Calculate estimated electricity production for a solar panel system at any location.",
        "url": "https://developer.nrel.gov/api/pvwatts/v6.json",
        "params": {
            "lat": "latitude (required)",
            "lon": "longitude (required)",
            "system_capacity": "system size in kW (required), e.g. 4",
            "azimuth": "panel direction in degrees, 180=south (required)",
            "tilt": "panel tilt angle in degrees (required), e.g. 20",
            "array_type": "0=fixed open rack, 1=fixed roof mount, 2=1-axis tracking (required)",
            "module_type": "0=standard, 1=premium, 2=thin film (required)",
            "losses": "system losses in %, e.g. 14 (required)",
        },
        "example": {"lat": 39.7, "lon": -104.9, "system_capacity": 4, "azimuth": 180, "tilt": 20, "array_type": 1, "module_type": 1, "losses": 14},
        "response_hint": "outputs.ac_annual (kWh/year), outputs.ac_monthly[], outputs.solrad_monthly[]",
    },
}


# ── Tool implementations ───────────────────────────────────────────────────────

def list_apis(category: str = "") -> dict:
    """Return catalog entries matching a category keyword (or all if empty)."""
    cat = category.lower()
    if not cat:
        return {k: {f: v[f] for f in ("agency", "name", "description")}
                for k, v in API_CATALOG.items()}

    keywords = cat.split()
    matches = {}
    for key, entry in API_CATALOG.items():
        text = f"{key} {entry['agency']} {entry['name']} {entry['description']}".lower()
        if any(kw in text for kw in keywords):
            matches[key] = entry
    return matches if matches else {"note": f"No APIs matched '{category}'", "all_keys": list(API_CATALOG.keys())}


def call_api(api_key: str, params: dict) -> dict:
    """
    Call any API from the catalog by its key name.
    Automatically injects the api.data.gov key (except USGS which needs none).
    Handles {fdcId} URL substitution for food_detail.
    """
    if api_key not in API_CATALOG:
        return {"error": f"Unknown api_key '{api_key}'. Call list_apis() to see options."}

    entry = API_CATALOG[api_key]
    url = entry["url"]

    # Handle path params (e.g. food_detail uses {fdcId})
    for param, value in list(params.items()):
        placeholder = "{" + param + "}"
        if placeholder in url:
            url = url.replace(placeholder, str(value))
            del params[param]

    # Domains that need no API key
    no_key_domains = (
        "usgs.gov", "epqs.nationalmap.gov",           # USGS
        "api.nhtsa.gov", "vpic.nhtsa.dot.gov",        # NHTSA
        "api.census.gov",                              # Census
        "clinicaltrials.gov",                          # NIH ClinicalTrials
        "images-api.nasa.gov",                         # NASA Image Library
        "exoplanetarchive.ipac.caltech.edu",           # NASA Exoplanets
        "api.weather.gov",                             # NOAA NWS
        "api.tidesandcurrents.noaa.gov",               # NOAA Tides
        "data.epa.gov",                                # EPA Envirofacts
        "api.bls.gov",                                 # BLS
        "data.sec.gov",                                # SEC EDGAR
        "banks.data.fdic.gov",                         # FDIC
        "www.federalregister.gov",                     # Federal Register
        "eutils.ncbi.nlm.nih.gov",                     # NCBI PubMed
        "osdr.nasa.gov", "genelab-data.ndc.nasa.gov",  # NASA GeneLab
    )

    # Build request headers
    headers = {}
    if "data.sec.gov" in url:
        headers["User-Agent"] = "api.data.gov-assistant fastlaneautorepair@gmail.com"

    if any(d in url for d in no_key_domains):
        pass  # no key needed
    else:
        params["api_key"] = DATAGOV_KEY

    try:
        r = requests.get(url, params=params, headers=headers, timeout=15)
        r.raise_for_status()
        data = r.json()
    except requests.HTTPError as e:
        return {"error": f"HTTP {e.response.status_code}", "body": e.response.text[:500]}
    except Exception as e:
        return {"error": str(e)}

    # Trim large responses so they fit in context
    return _trim(data)


def _trim(data, max_items: int = 8, max_str: int = 300) -> dict:
    """Recursively trim lists and long strings to keep context manageable."""
    if isinstance(data, dict):
        return {k: _trim(v, max_items, max_str) for k, v in data.items()}
    if isinstance(data, list):
        trimmed = [_trim(i, max_items, max_str) for i in data[:max_items]]
        if len(data) > max_items:
            trimmed.append({"_trimmed": f"...{len(data) - max_items} more items"})
        return trimmed
    if isinstance(data, str) and len(data) > max_str:
        return data[:max_str] + "…"
    return data


# ── Tool schemas for LM Studio ─────────────────────────────────────────────────

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "list_apis",
            "description": (
                "Browse the api.data.gov API catalog. "
                "Call this FIRST to discover which APIs exist before calling one. "
                "Pass a category keyword like 'food', 'energy', 'drug', 'college', 'earthquake'. "
                "Leave empty to see all available APIs."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "Topic keyword to filter APIs, e.g. 'food', 'solar', 'recall', 'ev', 'college'. Empty returns all.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "call_api",
            "description": (
                "Execute an API from the catalog using its key name and parameters. "
                "Get the full entry (with url, params, example) from list_apis first, "
                "then call this with the api_key and a params dict. "
                "The api.data.gov key is injected automatically."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "api_key": {
                        "type": "string",
                        "description": "The catalog key from list_apis, e.g. 'ev_stations', 'drug_recalls', 'college_scorecard'",
                    },
                    "params": {
                        "type": "object",
                        "description": "Query parameters as key-value pairs matching the API's documented params.",
                    },
                },
                "required": ["api_key", "params"],
            },
        },
    },
]

TOOL_FUNCTIONS = {
    "list_apis": list_apis,
    "call_api": call_api,
}

def _build_system_prompt() -> str:
    from datetime import datetime
    now = datetime.now()
    date_str = now.strftime("%A, %B %d, %Y")
    time_str = now.strftime("%I:%M %p %Z").strip()
    return f"""You are a helpful assistant with access to real US government data from 92 APIs across 25 agencies.

Today is {date_str}. Local time: {time_str}.

You have two tools:
1. list_apis(category) — browse the API catalog by keyword (food, weather, drug, earthquake, election, SEC, bank, jobs, energy, space, etc.)
2. call_api(api_key, params) — execute any API from the catalog

WORKFLOW:
- For simple questions: call list_apis once, then call_api once.
- For multi-part questions or comparisons: call list_apis to discover relevant APIs, then call call_api MULTIPLE TIMES IN THE SAME RESPONSE to fetch all needed data in parallel. You can include several call_api calls in one reply — do this whenever the question asks about more than one thing.
- Read each catalog entry carefully before calling — note the params and example.
- Summarize all the real data you retrieved.

EXAMPLES OF MULTI-CALL USE:
- "Compare solar potential in Austin and Denver" → call solar_resource twice (once per city) in one response
- "What's the weather and tide forecast for Miami?" → call noaa_weather_point + noaa_tides in one response
- "Show CPI, unemployment, and payroll" → call bls_cpi + bls_unemployment + bls_employment together
- "Drug recalls and adverse events for ibuprofen" → call drug_recalls + drug_adverse_events together

Be concise and factual. Always fetch real data — never make up numbers."""


# ── Agent loop ─────────────────────────────────────────────────────────────────

def get_model() -> str:
    try:
        models = client.models.list()
        return models.data[0].id if models.data else "local-model"
    except Exception:
        return "local-model"


def run_agent(user_question: str) -> str:
    messages = [
        {"role": "system", "content": _build_system_prompt()},
        {"role": "user", "content": user_question},
    ]

    model = get_model()
    print(f"  [model: {model}]")

    for iteration in range(15):
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            tools=TOOLS,
            tool_choice="auto",
            temperature=0.2,
        )

        msg = response.choices[0].message
        messages.append(msg)

        if not msg.tool_calls:
            return msg.content or ""

        for tc in msg.tool_calls:
            name = tc.function.name
            args = json.loads(tc.function.arguments)

            # pretty print the step
            if name == "list_apis":
                cat = args.get("category", "(all)")
                print(f"  [{iteration+1}] browsing catalog: '{cat}'")
            else:
                api = args.get("api_key", "?")
                params = args.get("params", {})
                print(f"  [{iteration+1}] calling {api}  params={json.dumps(params)}")

            try:
                result = TOOL_FUNCTIONS[name](**args)
                result_str = json.dumps(result, indent=2)
            except Exception as e:
                result_str = json.dumps({"error": str(e)})

            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": result_str,
            })

    return "Reached maximum iterations."


# ── CLI ────────────────────────────────────────────────────────────────────────

def main():
    print("api.data.gov AI Assistant  (LM Studio — multi-stage)")
    print("The LLM browses the API catalog, then calls what it needs.\n")
    print("Try:")
    examples = [
        "What's the nutrition in avocado?",
        "Find hydrogen fuel stations in California",
        "What side effects are reported for metformin?",
        "Has infant formula been recalled?",
        "How much solar energy hits Austin TX?",
        "What's the admission rate and tuition at MIT?",
        "Show me recent large earthquakes worldwide",
        "What are electricity rates in Denver Colorado?",
        "Show me today's NASA astronomy picture",
        "Are there any near-Earth asteroids this week?",
        "What safety complaints exist for the 2020 Toyota Camry?",
        "Show me vehicle recalls for Honda Accord 2019",
        "Decode VIN 1HGBH41JXMN109186",
        "What is the population and median income of each US state?",
        "Find recruiting clinical trials for breast cancer treatment",
        "What is the current weather on Mars?",
        "Search NASA photos of the Apollo moon landing",
        "What is the weather forecast for Austin TX?",
        "What are tide predictions for San Francisco Bay this week?",
        "What is the current streamflow of the Colorado River at Lees Ferry?",
        "What banks have failed in 2024?",
        "Show me Apple Inc SEC filings history",
        "What are the latest EPA rules from the Federal Register?",
        "What is the US national debt today?",
        "Search the Smithsonian for moon rock samples",
        "What is the federal per diem rate for Austin TX?",
        "Find PubMed articles on CRISPR cancer therapy",
        "What is current US inflation (CPI)?",
        "What is the current national unemployment rate?",
        "Show me recent solar flares and space weather events",
        "What are the electricity prices in Texas?",
    ]
    for ex in examples:
        print(f"  • {ex}")
    print()

    while True:
        try:
            question = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            break

        if not question or question.lower() in ("quit", "exit", "q"):
            print("Bye!")
            break

        print()
        answer = run_agent(question)
        print(f"\nAssistant: {answer}\n")
        print("─" * 60)


if __name__ == "__main__":
    main()
