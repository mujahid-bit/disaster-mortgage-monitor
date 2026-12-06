# Data dictionary — open county dataset v0.1.0

Three tables in `data/processed/`. All are CSV, UTF-8, one header row. `fips` is a 5-character
county code with leading zeros (read it as text: `pd.read_csv(..., dtype={"fips": str})`).

Geography: 3,232 counties and county equivalents from FEMA's National Risk Index v1.20, the
50 states, DC and Puerto Rico. Connecticut uses its 9 planning regions (Census geography since
2022), not its 8 former counties. US territories other than Puerto Rico are not covered.

Money is in nominal US dollars (not adjusted for inflation).

## county_profile.csv — one row per county (latest snapshot)

| Column | Meaning | Source |
|---|---|---|
| dataset_version | Version of this dataset | — |
| fips | 5-digit county FIPS code | NRI |
| state_abbr, state_name | State | NRI |
| county_name, county_type | County name and type (County, Parish, City, Planning Region, ...) | NRI |
| population | Population used by NRI | NRI v1.20 |
| nri_building_value_usd | Total building value exposed | NRI v1.20 |
| nri_risk_score | Composite risk score (0-100, national percentile-based) | NRI v1.20 |
| nri_risk_rating | Composite risk rating (Very Low ... Very High) | NRI v1.20 |
| nri_eal_total_usd | Expected annual loss, all consequence types | NRI v1.20 |
| nri_eal_building_usd | Expected annual loss to buildings | NRI v1.20 |
| nri_eal_building_rate | nri_eal_building_usd / nri_building_value_usd | derived |
| nri_eal_building_{hazard}_usd | Building expected annual loss for hurricane, inland_flood, coastal_flood, wildfire, tornado, strong_wind, hail, earthquake, winter_weather | NRI v1.20 |
| nri_sovi_score | Social vulnerability score | NRI v1.20 |
| nri_resilience_score | Community resilience score | NRI v1.20 |
| acs_owner_occupied | Owner-occupied housing units | ACS 2020-24 B25081_001 |
| acs_with_mortgage | Owner-occupied units with a mortgage, contract to purchase, or similar debt | ACS 2020-24 B25081_002 |
| acs_with_mortgage_moe | 90% margin of error of acs_with_mortgage | ACS 2020-24 |
| acs_without_mortgage | Owner-occupied units without a mortgage | ACS 2020-24 B25081_009 |
| acs_mortgage_share | acs_with_mortgage / acs_owner_occupied | derived |
| nfip_res_structures | Residential structures (FEMA count) | NFIP Residential Penetration Rates |
| nfip_res_policies | Residential NFIP policies in force | same |
| nfip_penetration_rate | nfip_res_policies / nfip_res_structures | same |
| nfip_sfha_structures | Residential structures in the Special Flood Hazard Area (high-risk zone) | same |
| nfip_sfha_policies | Residential NFIP policies in the SFHA | same |
| nfip_penetration_rate_sfha | SFHA policies / SFHA structures (can exceed 1, see below) | same |
| nfip_penetration_as_of | Date of FEMA's penetration snapshot | same |
| nfip_uninsured_share | 1 − nfip_penetration_rate, clipped to [0, 1] | derived |
| nfip_uninsured_share_sfha | 1 − nfip_penetration_rate_sfha, clipped to [0, 1] | derived |
| nfip_penetration_capped | True if a penetration rate exceeded 1 (policies > structures) and the uninsured share was clipped to 0 | derived |
| decl_last10y | Distinct disaster declarations (DR, EM, FM) with incident start in the last 10 full years | OpenFEMA |
| decl_major_last10y | Same, major disaster declarations (DR) only | OpenFEMA |
| nfip_claims_last10y | NFIP claims with year of loss in the last 10 full years | NFIP Claims v3 |
| nfip_paid_last10y_usd | NFIP building + contents + ICC payments on those claims | NFIP Claims v3 |
| nonrenewal_rate_2018, nonrenewal_rate_2023 | Homeowners insurance non-renewal rate | Senate Budget Committee |

## county_year.csv — one row per county per year, 1980 to the current year

| Column | Meaning |
|---|---|
| fips, state_abbr, county_name, year | Keys |
| decl_total | Distinct disaster declarations (any type) whose incident began this year |
| decl_major | Same, major disaster (DR) only |
| decl_hurricane, decl_coastal_storm, decl_flood, decl_severe_storm, decl_fire, decl_winter, decl_earthquake, decl_other | Declarations by incident category (see METHOD.md for the mapping) |
| nfip_claims | NFIP claims with this year of loss (all occupancy types) |
| nfip_claims_residential | NFIP claims on residential buildings (occupancy types 1-3, 11-16) |
| nfip_paid_usd | NFIP net building + contents + ICC payments on those claims |
| nonrenewal_rate | Homeowners insurance non-renewal rate (2018-2023 only) |
| nonrenewals, policies_in_force | Counts behind the rate (blank when the source reports a group of counties together) |
| nonrenewal_grouped | True if the source reported this county as part of a group (the group rate is repeated for each member) or the value is a Connecticut region estimate |
| nonrenewal_small_base | True if fewer than 500 policies were in force (rate is unstable) |

## declaration_counties.csv — one row per (declaration, county)

| Column | Meaning |
|---|---|
| declaration_id | FEMA declaration string, e.g. DR-4955-FL |
| disaster_number | FEMA disaster number |
| declaration_type | DR major disaster, EM emergency, FM fire management |
| state | State or territory code |
| fips | County code (current geography) |
| designated_area | Area name as written by FEMA |
| statewide | True if FEMA designated the whole state (expanded here to every county) |
| area_weight | Share of the county's owner-occupied homes inside the declared area. 1.0 except for Connecticut planning regions that only partly overlap declared former counties |
| incident_type | FEMA incident type |
| incident_category | Grouped category used in county_year |
| declaration_title | FEMA declaration title |
| incident_begin, incident_end, declaration_date | Dates (YYYY-MM-DD) |
| ia_program, ih_program, pa_program | Individual Assistance, Individuals and Households, Public Assistance declared |
| in_spine | False for areas outside the county dataset (territories other than Puerto Rico) |

## build_metadata.json

Build time, version, row counts, coverage counts, and for every input the URL, retrieval time,
size in bytes and SHA-256 checksum.

## Recovery Gap outputs (briefs/<name>/recovery_*.csv)

One row per 2020 census tract (`recovery_tracts.csv`) or county (`recovery_counties.csv`).
Counts cover owner-occupied primary residences in FEMA Individual Assistance registrations.
Definitions: docs/METHOD.md section 6.

| Column | Meaning |
|---|---|
| tract / fips | 11-digit 2020 census tract / 5-digit county |
| owner_registrations | Owner-occupied primary homes that registered for FEMA assistance |
| owners_damaged | With FEMA-verified real-property damage |
| owners_destroyed | Destroyed |
| owners_uninsured_damaged | Damaged, no insurance applicable to the damage |
| owners_flood_damage_no_flood_ins | Flood-damaged, no flood insurance |
| owners_uninsured_needing_repair | Uninsured damaged, repairs required for habitability (or destroyed) |
| owners_stranded | Uninsured, needing repair, no FEMA repair/replacement award so far |
| owners_stranded_low_income | Stranded with household income of $30,000 or less |
| uninsured_share_of_damaged | owners_uninsured_damaged / owners_damaged |
| verified_loss_usd, fema_repair_paid_usd, unfunded_gap_usd | FEMA verified loss, FEMA repair + replacement awards, and unmet need of uninsured owners (standardized amounts in recent disasters; see METHOD) |
| mortgage_share | Share of owner-occupied homes with a mortgage in the tract (ACS 2020-24) |
| est_mortgaged_stranded, est_mortgaged_uninsured_damaged | Counts × mortgage_share |
