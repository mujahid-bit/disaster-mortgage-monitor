# Changelog

## Unreleased

- The daily update refreshes recovery-gap numbers for disasters declared in the last 180 days.
- The daily update redraws `briefs/monitor-preview.png`, the link-preview picture for the live monitor page.

## 0.2.0 — 2026-12-06

- Homeowner Recovery Gap: tract- and county-level counts of damaged owner-occupied homes with no
  applicable insurance, and of "stranded" owners (needs repair, no FEMA repair award), from FEMA's
  daily Individuals and Households Program registrations, with estimated mortgaged share.
- Briefs include the recovery gap when the declaration has Individual Assistance.
- New command: `python -m dmim recovery <declaration ids>`.
- Validated against FEMA Housing Assistance Program owner totals for DR-4955-FL.

## 0.1.0 — 2026-12-06

- County dataset from public sources: county profile, county-year panel (1980-), declaration-county table.
- Connecticut planning-region conversion; retired FIPS codes mapped; non-renewal name matching.
- One-page PDF brief per declaration (or group of declarations), with county CSV, JSON summary and map.
- Daily `update` command that briefs new major disaster declarations.
- Delinquency figures use labeled external benchmarks pending the project's own estimates.
