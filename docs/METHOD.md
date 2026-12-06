# Method note — Disaster Mortgage Impact Monitor v0.1.0

This note explains every number in the dataset and the briefs: where it comes from, how it is
computed, and its limits. It is meant to be read by lenders, housing counselors, journalists and
researchers who need to know what they can rely on.

## 1. What the monitor does

When FEMA issues a major disaster declaration, the monitor identifies the declared counties and
publishes a one-page brief with:

1. how many owner-occupied homes in those counties have a mortgage,
2. how many homes in high-risk flood zones have no flood insurance,
3. how stressed the local homeowners insurance market was before the event,
4. the hazard and disaster history of those counties, and
5. the expected relative increase in short-term mortgage delinquency.

Everything is at county level. The monitor never scores individual properties.

## 2. Sources

| Source | Used for | Vintage |
|---|---|---|
| OpenFEMA Disaster Declarations Summaries v2 | Trigger, declared counties, disaster history | Refreshed daily by the update job |
| OpenFEMA FIMA NFIP Redacted Claims v3 | Claims history; early claims for the event | FEMA refreshes periodically; recent events are incomplete |
| OpenFEMA NFIP Residential Penetration Rates v1 | Flood insurance coverage | Snapshot date in `nfip_penetration_as_of` |
| FEMA National Risk Index v1.20 (Dec 2025) | County list, hazard baseline, expected annual loss | Static |
| Census ACS 2020-2024 5-year, table B25081 | Owner-occupied homes with and without a mortgage | Annual |
| Senate Budget Committee non-renewal data (Zenodo 14829684) | Homeowners insurance non-renewal rates | 2018-2023, static |
| Census Connecticut county-to-region crosswalk | Connecticut geography change | Static |
| Census cartographic boundaries, counties, 2024 | Maps | Static |

Each raw file's URL, retrieval time and SHA-256 checksum is recorded in `data/raw/manifest.json`
and copied into `build_metadata.json`, so any release can be reproduced from exact inputs.

## 3. Geography

- **County list.** The 3,232 counties in the National Risk Index (50 states, DC, Puerto Rico).
- **Statewide declarations** are applied to every county in the state.
- **Connecticut.** Since 2022 the Census Bureau uses 9 planning regions instead of 8 counties.
  NRI, ACS and NFIP penetration use the regions; FEMA declarations, NFIP claims and the Senate
  data still use the old counties. We convert using the Census town-level crosswalk, weighting
  each town by its owner-occupied homes (ACS B25081):
  - a region counts as declared if it overlaps a declared former county; `area_weight` records
    the share of the region's homes inside declared former counties, and brief totals scale by it;
  - claims are split across regions in proportion to the former county's homes in each region
    (so Connecticut claim counts can be fractional before rounding);
  - non-renewal rates are the home-weighted average of the overlapping former counties.
- **Retired county codes** in older FEMA records (Shannon SD, Bedford city VA, and several
  Alaska areas) are mapped to their current counties.
- Pacific territories (American Samoa, Guam, Northern Mariana Islands, Marshall Islands,
  Micronesia) are not in the NRI and are listed as "not covered" in briefs.

## 4. Variables

**Mortgaged homes.** ACS B25081_002: owner-occupied units with a mortgage, contract to purchase
or similar debt. 5-year estimates carry sampling error; briefs report the 90% margin of error,
combined across counties as the square root of the sum of squared county margins (the Census
Bureau's standard approximation).

**Flood insurance coverage.** FEMA residential NFIP policies divided by FEMA residential
structures, for the whole county and for the Special Flood Hazard Area (SFHA, the 1%-annual-
chance zone). In a few counties policies exceed structures (e.g. Orleans Parish SFHA); there the
uninsured share is clipped to 0 and `nfip_penetration_capped` is set. Private flood insurance is
not counted, so the uninsured share is an upper bound on homes with no flood insurance at all.

**Insurance non-renewals.** Non-renewals divided by policies in force, as reported by insurers to
the Senate Budget Committee. Some counties are reported in groups; the group rate is repeated for
each member and `nonrenewal_grouped` is set. Rates on fewer than 500 policies are flagged as
unstable. In briefs, the multi-county rate is weighted by owner-occupied homes. The data end in
2023, which briefs state.

**Disaster history.** Distinct declarations per county by the year the incident began. Incident
types are grouped as follows: hurricane = Hurricane, Tropical Storm, Typhoon, Tropical
Depression; coastal_storm = Coastal Storm (mostly nor'easters); flood = Flood, Dam/Levee Break;
severe_storm = Severe Storm, Tornado; fire = Fire; winter = Snowstorm, Severe Ice Storm, Winter
Storm, Freezing; earthquake = Earthquake, Mud/Landslide, Volcanic Eruption, Tsunami;
other = everything else (including Biological, so 2020 COVID-19 declarations appear in every
county).

**NFIP claims.** Counted by year of loss. Paid = net building + net contents + Increased Cost of
Compliance payments. For a specific event, briefs count claims whose date of loss falls between
the incident start and 30 days after the incident end. FEMA's claims file lags, so event claims
for recent disasters are incomplete and labeled as such.

**Hazard baseline.** NRI expected annual loss to buildings, and the NRI composite risk rating.

## 5. Delinquency effect

Briefs report the expected relative increase in the short-term probability of delinquency for
loans that were current before the event.

- **v0.1 uses external benchmarks**, clearly labeled "Benchmark (not yet our estimate)": +21% for
  tropical storms and hurricanes, +18% for floods, roughly +250% for wildfires, as published by
  ICE (blog "Climate risk is reshaping the U.S. housing market" and the ICE Climate Risk Housing
  whitepaper): increases in delinquency probability within one to three months of the event.
  They are point estimates from a proprietary model, not event-specific, and are used only until
  this project's own estimates replace them.
- Incident types without a benchmark (severe storms, coastal storms, winter storms, and others)
  show no delinquency figure.
- **Phase 4** replaces the benchmarks with this project's own causal estimates, given as ranges
  (low-high). They go in `data/model/uplift_ranges.csv` with columns
  `incident_category, uplift_low, uplift_high, source`. When that file exists, briefs use it and
  label the figure "Our estimate". Only model coefficients and aggregated outputs are published;
  no loan-level records from Freddie Mac or Fannie Mae are redistributed.

The figure is a relative change, not a forecast of the number of delinquent loans.

## 6. Homeowner Recovery Gap (from v0.2.0)

The sections above describe exposure: who could be hurt. This section measures, from observed
FEMA records, who *was* hurt and is left without the money to repair.

**Source.** OpenFEMA "Individuals and Households Program — Valid Registrations v2": one
anonymized record per household that applied for FEMA disaster assistance, with ownership,
insurance status, FEMA inspection results and awards, income band and 2020 census block group.
FEMA refreshes it daily, so counts grow in the weeks after a declaration. It exists only for
declarations with Individual Assistance; Public Assistance-only declarations have no records.

**Population.** Owner-occupied primary residences (`ownRent = O`, `primaryResidence = true`).

**Definitions.**
- *Damaged*: FEMA-verified real-property loss greater than zero.
- *Applicable insurance*: flood insurance if the damage involved flooding (standard homeowners
  policies exclude flood), otherwise homeowners or flood insurance. Insurance status is
  self-reported at registration; settlement amounts are not in the data.
- *Uninsured damaged*: damaged with no applicable insurance.
- *Needs repair*: FEMA inspection found repairs required for the home to be habitable, or the
  home was destroyed.
- *Stranded*: uninsured damaged, needs repair, and no FEMA repair or replacement award so far.
  Some will still receive awards (applications are open for weeks), so the count describes the
  situation on the data date. Stranded owners are the households with the least means to repair
  and the highest risk of falling behind on a mortgage.
- *Low income*: household income band of $30,000 or less.
- *Estimated mortgaged*: count multiplied by the share of owner-occupied homes with a mortgage
  in the same census tract (ACS B25081). This assumes mortgage status among registrants matches
  the tract; registrants skew lower-income, who are somewhat less likely to have a mortgage, so
  the estimate is likely an upper bound. Tracts missing from ACS fall back to the county share.

**Dollar amounts.** In 2026 declarations FEMA records verified loss as a small set of standard
amounts (e.g. $7,500, $15,000) rather than measured repair costs, so dollar "unmet need" is
reported only in the CSV and flagged (`loss_values_standardized`). Briefs use household counts.

**Validation.** For DR-4955-FL (December 6, 2026) our totals match FEMA's separately published
"Housing Assistance Program Data — Owners": 29,324 owner registrations in both, $43.59M in repair
and replacement awards in both, and 14,771 vs 14,776 inspections. For Hurricane Helene in Florida
(DR-4828-FL, 320,064 registrations): 169,837 owner registrations in both, $301.64M in awards in
both, 72,974 vs 73,126 inspections (the small difference is because we count primary residences
only). Helene (2024) records carry measured loss amounts; 2026 records carry standardized ones.

**Outputs** (in `briefs/<name>/`): `recovery_tracts.csv` (per 2020 census tract),
`recovery_counties.csv`, `recovery_summary.json`. Only aggregate counts are published; no
household-level records leave the pipeline.

## 7. Known limitations

- County averages hide large differences within counties; a declaration does not mean every home
  was damaged.
- ACS figures are 5-year averages (2020-2024) and lag current conditions.
- Non-renewal data stop in 2023 and come from a one-time congressional request.
- NFIP coverage ignores private flood insurance.
- Benchmarks in v0.1 are external and not specific to the event.

## 8. Versioning

Releases follow semantic versioning. Each release is archived on Zenodo with a DOI, the build
metadata and the input checksums. Changes to methods are listed in CHANGELOG.md.
