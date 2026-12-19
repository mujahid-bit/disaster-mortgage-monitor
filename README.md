# Disaster Mortgage Impact Monitor

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24905307.svg)](https://doi.org/10.5281/zenodo.24905307)

A free, open tool that estimates how a US federal disaster declaration affects homeowners with
mortgages, county by county, within days of the declaration.

For each FEMA major disaster declaration it publishes a one-page brief covering:

- owner-occupied homes with a mortgage in the declared counties (Census ACS),
- homes in high-risk flood zones without flood insurance (FEMA NFIP),
- homeowners insurance non-renewal rates before the event (Senate Budget Committee data),
- hazard baseline and disaster history (FEMA National Risk Index, OpenFEMA),
- the expected relative increase in short-term mortgage delinquency, and
- **the Homeowner Recovery Gap**: from FEMA's daily household assistance records, how many
  owner-occupied homes were damaged with no insurance that covers the damage, and how many of
  those owners still need repairs to make the home livable with no FEMA repair award. These
  "stranded" homeowners are counted by census tract, with an estimate of how many have a
  mortgage, weeks before any delinquency shows up in servicer data.

Underneath is an **open county dataset**: one row per county per year from 1980, plus a county
profile and a declaration-to-county table. It is built entirely from public sources, versioned,
and documented.

Comparable rapid impact analysis today exists mostly inside paid vendor products. This project
makes it free for credit unions, community banks, servicers, housing counselors, state housing
agencies, journalists and researchers.

**Example:** [Hurricane Isaias (2026) brief](briefs/hurricane-isaias-2026/brief.pdf)

**Paper:** Merchant, M. (2026). *Stranded Homeowners: Measuring Uninsured, Unrepaired Disaster
Damage and Mortgage Risk from FEMA Registrations in Near Real Time.* SSRN working paper 7793781.
https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7793781

## Quick start

Requires Python 3.9+.

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python -m dmim fetch      # download public sources (about 300 MB) into data/raw/
.venv/bin/python -m dmim build      # build the county dataset into data/processed/
.venv/bin/python -m dmim latest     # list recent major disaster declarations
.venv/bin/python -m dmim brief DR-4955-FL DR-4963-AL --name "Hurricane Isaias (2026)"
.venv/bin/python -m dmim recovery DR-4955-FL   # recovery gap only (tract and county CSVs)
.venv/bin/python -m dmim update     # daily job: refresh, rebuild, brief new declarations
```

Briefs are written to `briefs/<name>/` as `brief.pdf`, `counties.csv`, `summary.json` and
`map.png`. `briefs/index.json` lists every brief made by `update`.

## Dataset

| File | Rows | Contents |
|---|---|---|
| `data/processed/county_profile.csv` | 3,232 | Latest snapshot per county: mortgages, flood insurance, non-renewals, NRI risk, recent history |
| `data/processed/county_year.csv` | ~152,000 | Per county per year since 1980: declarations by type, NFIP claims and payments, non-renewals |
| `data/processed/declaration_counties.csv` | ~128,000 | Every FEMA declaration and the counties it covers |
| `data/processed/build_metadata.json` | — | Version, build time, input URLs and SHA-256 checksums |

- Column definitions: [docs/DATA_DICTIONARY.md](docs/DATA_DICTIONARY.md)
- How every number is computed and its limits: [docs/METHOD.md](docs/METHOD.md)

## Sources

All inputs are public: OpenFEMA (disaster declarations, NFIP claims, NFIP penetration rates),
FEMA National Risk Index v1.20, Census ACS 2020-2024 (table B25081), Senate Budget Committee
homeowners insurance non-renewal data (Zenodo record 14829684), and Census geography files.
No proprietary or loan-level data are redistributed.

## Citation

If you use the dataset, briefs or software, please cite:

> Merchant, M. (2026). *Disaster Mortgage Impact Monitor: open county dataset and rapid disaster
> briefs* (Version 0.2.0) [Data set and software]. Zenodo. https://doi.org/10.5281/zenodo.24905308

To cite all versions (always resolves to the latest), use https://doi.org/10.5281/zenodo.24905307.
Machine-readable metadata: [CITATION.cff](CITATION.cff).

## License

Code: MIT ([LICENSE](LICENSE)). Data and briefs: CC BY 4.0 ([LICENSE-DATA.md](LICENSE-DATA.md)).
Fonts in `dmim/fonts/`: IBM Plex, SIL Open Font License 1.1 ([OFL.txt](dmim/fonts/OFL.txt)).

## Status

v0.2.0. County dataset, brief generator and Homeowner Recovery Gap work. Next: public map site with automatic
publishing, then the project's own delinquency estimates in place of external benchmarks.
See [CHANGELOG.md](CHANGELOG.md).
