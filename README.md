# govmind

A local AI agent powered by LM Studio that answers questions using **93 real US government APIs across 25 agencies** — no hallucinations, no paywalls, no cloud required.

Ask it anything about weather, drug recalls, election finance, SEC filings, NASA space data, vehicle safety, college stats, clinical trials, economic indicators, and more. It browses its own catalog, picks the right APIs, calls them in parallel when needed, and returns real data every time.

---

## How it works

govmind is a two-tool agentic loop:

1. **`list_apis(category)`** — searches a built-in catalog of 93 government APIs by keyword
2. **`call_api(api_key, params)`** — executes any API from the catalog, automatically handling auth, path parameter substitution, and response trimming

Your LM Studio model sees both tools, uses `list_apis` to find what it needs, then fires one or more `call_api` calls — in parallel when answering multi-part questions.

```
You: What are the weather alerts in Texas and the latest EPA regulations?

  [1] browsing catalog: 'weather alerts'
  [1] browsing catalog: 'EPA regulations'
  [2] calling noaa_weather_alerts  params={"area": "TX", "status": "actual"}
  [2] calling federal_register     params={"per_page": 5, "order": "newest", "conditions[agencies][]": "environmental-protection-agency"}```

---

## Agencies & APIs

### USDA
| Key | Description |
|-----|-------------|
| `food_nutrition` | FoodData Central — search any food for calories, macros, vitamins, minerals |
| `food_detail` | FoodData Central — full nutrient profile by FDC ID |

### NREL (Dept of Energy)
| Key | Description |
|-----|-------------|
| `ev_stations` | EV charging stations by location, ZIP, city, or state |
| `alt_fuel_stations` | CNG, LPG, hydrogen, biodiesel, ethanol stations |
| `solar_resource` | Annual average solar irradiance for any lat/lon |
| `utility_rates` | Residential/commercial electricity & gas rates by location |
| `pvwatts` | Solar panel output calculator — estimated kWh/year for any address |

### FDA (openFDA)
| Key | Description |
|-----|-------------|
| `drug_adverse_events` | Drug adverse event reports from FAERS |
| `drug_labels` | Official drug labeling: indications, warnings, dosage |
| `drug_recalls` | Drug recall enforcement history |
| `drug_ndc` | Drug NDC directory — generics, brands, manufacturers |
| `drug_approvals` | FDA-approved drug applications (NDA, ANDA, BLA) since 1939 |
| `drug_shortages` | Current and historical drug shortage information |
| `food_recalls` | Food recall enforcement history |
| `food_adverse_events` | Adverse event reports for foods, supplements, cosmetics (CAERS) |
| `device_recalls` | Medical device recall history |
| `device_adverse_events` | Medical device adverse event reports (MAUDE) |
| `device_510k` | Medical device 510(k) premarket clearances |
| `device_pma` | Medical device premarket approvals (Class III) |
| `device_classification` | FDA medical device classification database |
| `device_udi` | Unique Device Identifier database |
| `tobacco_problems` | Tobacco product consumer problem reports |
| `animal_vet_adverse_events` | Adverse events for animal drugs, vaccines, devices |

### Dept of Education
| Key | Description |
|-----|-------------|
| `college_scorecard` | College Scorecard — graduation rates, costs, earnings, admission rates |

### USGS
| Key | Description |
|-----|-------------|
| `earthquakes` | Earthquake catalog — search by location, magnitude, time range |
| `usgs_streamflow` | Real-time streamflow and water levels from monitoring stations |
| `usgs_elevation` | Elevation in feet/meters for any US lat/lon |

### National Park Service
| Key | Description |
|-----|-------------|
| `nps_parks` | All 474 National Parks — descriptions, fees, hours, activities |
| `nps_campgrounds` | Campgrounds — reservations, amenities, fees |
| `nps_alerts` | Active closures, hazards, and notices |
| `nps_events` | Upcoming ranger programs, festivals, guided tours |
| `nps_things_to_do` | Activities: hiking, fishing, stargazing, and more |
| `nps_visitor_centers` | Visitor center locations, hours, amenities |
| `nps_articles` | 19,000+ educational articles on park history, wildlife, geology |
| `nps_news` | Official press releases from National Parks |
| `nps_people` | Historical figures associated with National Parks |
| `nps_places` | 17,000+ specific locations: trailheads, viewpoints, passport stamps |
| `nps_activities` | Full activity taxonomy across all parks |
| `nps_passes` | Entrance fees, America the Beautiful pass info |

### FEC (Federal Election Commission)
| Key | Description |
|-----|-------------|
| `fec_candidates` | Federal election candidates with fundraising totals |
| `fec_committees` | PACs and Super PACs — financial summaries |
| `fec_presidential_totals` | Presidential campaign financial totals |
| `fec_elections` | Election results by office, state, and cycle |
| `fec_contributions` | Itemized individual campaign contributions (Schedule A) |
| `fec_disbursements` | Campaign spending records (Schedule B) |
| `fec_independent_expenditures` | Super PAC independent expenditures (Schedule E) |
| `fec_election_dates` | Official federal election dates and filing deadlines |

### Congress.gov (Library of Congress)
| Key | Description |
|-----|-------------|
| `congress_bills` | Congressional bills since 1973 |
| `congress_members` | Current and historical members of Congress |
| `congress_amendments` | Amendments to bills |
| `congress_summaries` | Plain-language CRS bill summaries |
| `congress_committees` | House and Senate committees |
| `congress_hearings` | Committee hearing records |
| `congress_nominations` | Presidential nominations to the Senate |
| `congress_treaties` | International treaties sent for Senate ratification |

### NASA
| Key | Description |
|-----|-------------|
| `nasa_apod` | Astronomy Picture of the Day |
| `nasa_neo` | Near-Earth Object tracker — asteroids, hazard status, distances |
| `nasa_donki_flares` | Solar flare events (X, M, C class) from DONKI |
| `nasa_donki_cme` | Coronal mass ejection events |
| `nasa_insight_weather` | Daily weather from InSight Mars lander |
| `nasa_images` | Search NASA's entire photo and video archive (Apollo, ISS, Hubble, rovers) |
| `nasa_epic` | Full-disk Earth images from DSCOVR spacecraft |
| `nasa_exoplanets` | NASA Exoplanet Archive — ADQL SQL query interface |

### NHTSA (Dept of Transportation)
| Key | Description |
|-----|-------------|
| `nhtsa_complaints` | Consumer vehicle safety complaints |
| `nhtsa_recalls` | Official NHTSA vehicle safety recalls |
| `nhtsa_safety_ratings` | NHTSA 5-Star Safety Ratings |
| `nhtsa_vpic_models` | All vehicle models for a given manufacturer |
| `nhtsa_vpic_decode` | VIN decoder — make, model, year, engine, body type |

### US Census Bureau
| Key | Description |
|-----|-------------|
| `census_population` | ACS population, median income, education, housing by state |

### NIH / National Library of Medicine
| Key | Description |
|-----|-------------|
| `clinical_trials` | ClinicalTrials.gov — search by condition, drug, status, phase |
| `pubmed_search` | PubMed — search 35M+ biomedical research articles |
| `pubmed_fetch` | PubMed — fetch full article details by PMID |

### NOAA / National Weather Service
| Key | Description |
|-----|-------------|
| `noaa_weather_point` | Step 1: convert lat/lon to NWS grid coordinates |
| `noaa_weather_forecast` | 7-day weather forecast by NWS grid |
| `noaa_weather_hourly` | Hourly forecast (156 periods) by NWS grid |
| `noaa_weather_alerts` | Active weather alerts: tornado warnings, flood watches, etc. |
| `noaa_tides` | Tide predictions and water levels for NOAA coastal stations |

### EPA
| Key | Description |
|-----|-------------|
| `epa_tri_facilities` | Toxic Release Inventory facilities by state |

### EIA (Dept of Energy)
| Key | Description |
|-----|-------------|
| `eia_electricity` | Retail electricity sales — revenue, price, sales by state/sector |
| `eia_gasoline` | Weekly retail gasoline and diesel prices by region |

### BLS (Dept of Labor)
| Key | Description |
|-----|-------------|
| `bls_cpi` | Consumer Price Index (CPI-U) — monthly inflation indicator |
| `bls_unemployment` | National unemployment rate (seasonally adjusted) |
| `bls_employment` | Total nonfarm payroll employment |

### SEC (Securities and Exchange Commission)
| Key | Description |
|-----|-------------|
| `sec_company_filings` | EDGAR filing history for any public company (10-K, 10-Q, 8-K) |
| `sec_company_facts` | Full XBRL financial data — revenue, assets, EPS, full history |

### FDIC
| Key | Description |
|-----|-------------|
| `fdic_banks` | All FDIC-insured banks — assets, location, charter, est. date |
| `fdic_failures` | All bank failures since 1934 (4,000+ closures) |

### Federal Register / National Archives
| Key | Description |
|-----|-------------|
| `federal_register` | Federal rules, proposed rules, notices, presidential documents |

### GPO / GovInfo
| Key | Description |
|-----|-------------|
| `govinfo_collections` | All official US government publication collections |
| `govinfo_packages` | Documents published in a date range by collection |

### Smithsonian Institution
| Key | Description |
|-----|-------------|
| `smithsonian_search` | 11M objects across all Smithsonian museums |

### GSA (General Services Administration)
| Key | Description |
|-----|-------------|
| `gsa_perdiem` | Federal per diem (lodging + meals) rates for any US city |

### NASA / CalTech IPAC
| Key | Description |
|-----|-------------|
| `nasa_exoplanets` | Exoplanet Archive — query confirmed exoplanets via ADQL SQL |

---

## Prerequisites

- **Python 3.9+**
- **[LM Studio](https://lmstudio.ai/)** running locally with a model loaded and the local server enabled
- A free **[api.data.gov](https://api.data.gov/signup/)** API key

A tool-calling capable model works best. Tested with Qwen2.5, Mistral, and Llama 3 variants in LM Studio.

---

## Installation

```bash
git clone https://github.com/RawdogReverend/govmind.git
cd govmind

pip install openai requests python-dotenv
```

Copy the example env file and add your keys:

```bash
cp .env.example .env
```

Edit `.env`:

```
DATAGOV_KEY=your_api_data_gov_key_here
LMSTUDIO_URL=http://localhost:1234/v1
```

---

## Usage

Start LM Studio, load a model, enable the local server, then:

```bash
python agent.py
```

The prompt lists example questions to get you started. Type anything and press Enter.

```
You: What are the nutrition facts for a slice of whole wheat bread?
You: Show me vehicle recalls for a 2021 Ford F-150
You: What is the weather forecast for Chicago this week?
You: Find clinical trials recruiting for Alzheimer's treatment
You: Show Apple's recent SEC filings and latest revenue figures
You: How much solar energy hits Austin TX and what are the electricity rates there?
You: What drug shortages are currently active?
You: Show me the largest bank failures of 2023
You: What were the biggest Super PAC expenditures in the 2024 election?
You: Find PubMed articles on mRNA vaccine efficacy published in 2024
You: What asteroids are passing close to Earth this week?
You: Compare unemployment and CPI trends over the last year
```

To exit: type `quit`, `exit`, or press `Ctrl+C`.

---

## How multi-call queries work

When you ask a multi-part question, govmind fires several `call_api` calls in a single LLM turn, getting all the data before composing its answer:

```
You: Show me drug recalls, adverse events, and current shortages for ibuprofen

  [1] browsing catalog: 'drug recall adverse shortage'
  [2] calling drug_recalls         params={"search": "product_description:ibuprofen", "limit": 5}
  [2] calling drug_adverse_events  params={"search": "patient.drug.openfda.generic_name:ibuprofen", "limit": 3}
  [2] calling drug_shortages       params={"search": "generic_name:ibuprofen", "limit": 5}
```

---

## Architecture

```
agent.py
├── API_CATALOG          dict of 93 endpoints with params, examples, response hints
├── list_apis()          keyword search over catalog → returns matching entries
├── call_api()           HTTP GET with auto auth injection, path param substitution, response trimming
├── _build_system_prompt()  dynamic system prompt with current date/time
├── run_agent()          agentic loop: LLM ↔ tool calls, up to 15 iterations
└── main()               CLI with example questions
```

Auth is handled automatically:
- APIs requiring an `api.data.gov` key get it injected silently
- Free APIs (USGS, NOAA, SEC, BLS, Census, etc.) skip the key entirely
- SEC EDGAR gets the required `User-Agent` header automatically

Response trimming (`_trim()`) recursively caps lists at 8 items and strings at 300 chars to keep the LLM context manageable on large payloads.

---

## Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `DATAGOV_KEY` | *(required)* | Your [api.data.gov](https://api.data.gov/signup/) key |
| `LMSTUDIO_URL` | `http://localhost:1234/v1` | LM Studio server endpoint |

If LM Studio is running on another machine on your network, set `LMSTUDIO_URL` to that machine's IP.

---

## License

MIT
