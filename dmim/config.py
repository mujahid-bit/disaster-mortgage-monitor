"""Paths, source URLs and constants for the Disaster Mortgage Impact Monitor."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"
BRIEFS = ROOT / "briefs"

DATASET_VERSION = "0.2.0"


# Every source used by the pipeline. `file` is the name of the cached raw copy.
SOURCES = {
    "declarations": {
        "title": "OpenFEMA Disaster Declarations Summaries v2",
        "url": "https://www.fema.gov/api/open/v2/DisasterDeclarationsSummaries.parquet",
        "file": "DisasterDeclarationsSummaries_v2.parquet",
        "landing": "https://www.fema.gov/openfema-data-page/disaster-declarations-summaries-v2",
    },
    "nfip_claims": {
        "title": "OpenFEMA FIMA NFIP Redacted Claims v3",
        "url": "https://www.fema.gov/about/reports-and-data/openfema/v3/NfipClaimsV3.parquet",
        "file": "NfipClaimsV3.parquet",
        "landing": "https://www.fema.gov/openfema-data-page/fima-nfip-redacted-claims-v3",
    },
    "nfip_penetration": {
        "title": "OpenFEMA NFIP Residential Penetration Rates v1",
        "url": "https://www.fema.gov/api/open/v1/NfipResidentialPenetrationRates.csv",
        "file": "NfipResidentialPenetrationRates_v1.csv",
        "landing": "https://www.fema.gov/openfema-data-page/nfip-residential-penetration-rates-v1",
    },
    "nri": {
        "title": "FEMA National Risk Index v1.20 (December 2025), county table",
        "url": "https://www.fema.gov/about/reports-and-data/openfema/nri/v120/NRI_Table_Counties.zip",
        "file": "NRI_Table_Counties_v120.zip",
        "landing": "https://www.fema.gov/flood-maps/products-tools/national-risk-index",
    },
    "acs_mortgage": {
        "title": "Census ACS 2020-2024 5-year, table B25081 (Mortgage Status)",
        "url": "https://www2.census.gov/programs-surveys/acs/summary_file/2024/table-based-SF/data/5YRData/acsdt5y2024-b25081.dat",
        "file": "acsdt5y2024-b25081.dat",
        "landing": "https://www.census.gov/programs-surveys/acs/data/summary-file.html",
    },
    "nonrenewals": {
        "title": "Senate Budget Committee homeowners insurance non-renewal data, 2018-2023 (Zenodo 14829684)",
        "url": "https://zenodo.org/api/records/14829684/files/data_with_states.csv/content",
        "file": "senate_nonrenewals_2018_2023_with_states.csv",
        "landing": "https://zenodo.org/records/14829684",
    },
    "ct_crosswalk": {
        "title": "Census Bureau Connecticut county to planning region crosswalk (county subdivisions)",
        "url": "https://www2.census.gov/geo/docs/reference/ct_change/ct_cou_to_cousub_crosswalk.xlsx",
        "file": "ct_cou_to_cousub_crosswalk.xlsx",
        "landing": "https://www2.census.gov/geo/docs/reference/ct_change/",
    },
    "county_shapes": {
        "title": "Census Bureau cartographic boundary file, counties, 2024, 1:20m",
        "url": "https://www2.census.gov/geo/tiger/GENZ2024/shp/cb_2024_us_county_20m.zip",
        "file": "cb_2024_us_county_20m.zip",
        "landing": "https://www.census.gov/geographies/mapping-files/time-series/geo/cartographic-boundary.html",
    },
}

# Delinquency uplift used in briefs until the project's own causal estimates are added
# (data/model/uplift_ranges.csv, see docs/METHOD.md). Values are relative increases in the
# short-term delinquency probability of loans that were current before the event.
UPLIFT_BENCHMARKS = {
    "hurricane": {"uplift": 0.21, "label": "tropical storms and hurricanes"},
    "flood": {"uplift": 0.18, "label": "floods"},
    "fire": {"uplift": 2.50, "label": "wildfires"},
}
UPLIFT_BENCHMARK_SOURCE = (
    "ICE (Intercontinental Exchange), climate risk and housing research, 2025: delinquency probability "
    "rises about 21% after hurricanes, 18% after floods and roughly 250% after wildfires, within 1-3 months "
    "(external benchmark from a proprietary model)"
)

# OpenFEMA incident types grouped into the categories used in the dataset.
INCIDENT_GROUPS = {
    "Hurricane": "hurricane",
    "Tropical Storm": "hurricane",
    "Typhoon": "hurricane",
    "Tropical Depression": "hurricane",
    "Coastal Storm": "coastal_storm",
    "Flood": "flood",
    "Dam/Levee Break": "flood",
    "Severe Storm": "severe_storm",
    "Severe Storm(s)": "severe_storm",
    "Tornado": "severe_storm",
    "Fire": "fire",
    "Snowstorm": "winter",
    "Severe Ice Storm": "winter",
    "Winter Storm": "winter",
    "Freezing": "winter",
    "Earthquake": "earthquake",
    "Mud/Landslide": "earthquake",
    "Volcanic Eruption": "earthquake",
    "Tsunami": "earthquake",
}
INCIDENT_CATEGORIES = ["hurricane", "coastal_storm", "flood", "severe_storm", "fire", "winter", "earthquake", "other"]
