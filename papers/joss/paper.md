---
title: 'Disaster Mortgage Impact Monitor: open county data and rapid homeowner impact briefs for US disaster declarations'
tags:
  - Python
  - natural disasters
  - mortgages
  - flood insurance
  - FEMA
  - housing finance
authors:
  - name: Mujahid Merchant
    orcid: 0000-0000-0000-0000  # TODO add ORCID
    affiliation: 1
affiliations:
  - name: TODO add affiliation
    index: 1
date: TODO submission date
bibliography: paper.bib
---

<!-- DRAFT. JOSS requires the repository to be public with active development for more than six
months before submission, plus evidence of research use. Earliest realistic submission: mid-2027.
Update the numbers, the research impact statement and the AI disclosure before submitting. -->

# Summary

Every year the United States issues well over a hundred federal disaster declarations. After each
one, lenders, mortgage servicers, housing counselors and state housing agencies need to know how
many homeowners with mortgages are affected, how many lack insurance, and where help is most
needed. The Disaster Mortgage Impact Monitor (`dmim`) is a Python package that answers these
questions from public data. It builds a versioned county dataset that combines FEMA disaster
declarations, National Flood Insurance Program (NFIP) claims and policy coverage, the FEMA National
Risk Index, Census mortgage-status estimates and homeowners insurance non-renewal data. For any
declaration it produces a one-page brief (PDF, CSV, JSON, map). Its Homeowner Recovery Gap module
reads FEMA's daily household assistance registrations and counts, by census tract, owner-occupied
homes that were damaged without applicable insurance and still lack repair funding. A daily command
detects new declarations and briefs them automatically.

# Statement of need

Rapid post-disaster mortgage impact analysis exists mainly in commercial products, and several
public climate-housing resources were retired or frozen in 2025-2026. Researchers working on
disasters and housing finance repeatedly rebuild the same county panels from changing federal
sources (for example, OpenFEMA's NFIP claims moved from v2 to v3 in 2026, and Connecticut replaced
its counties with planning regions in 2022). `dmim` provides a maintained, tested, documented
pipeline with recorded input checksums, so results are reproducible and citable. The Recovery Gap
module turns FEMA's household registrations into an early, observed indicator of homeowners at risk
of payment distress, available weeks before delinquencies appear in servicer data. Target users are
researchers in housing finance and disaster economics, and practitioners at credit unions,
community banks, servicers, housing counseling agencies and state agencies.

# State of the field

FHFA's Mortgage Loan and Natural Disaster Dashboard [@fhfa2024] and the University of Maryland's
Mortgage Natural Hazard Analyzer [@umd2025] map *expected* hazard losses against mortgage exposure
using static data. United For ALICE's Disaster Assistance Tracker summarizes FEMA assistance by
income [@alice]. None measures observed, uninsured damage to owner-occupied homes after a specific
declaration, links it to mortgage exposure, or produces per-declaration briefs automatically.
Contributing to those projects was not feasible: they are dashboards rather than open, extensible
pipelines, and they do not ingest household registration data.

# Software design

`dmim` is organized as small modules: `sources` (download with SHA-256 manifest), `build` (county
dataset), `brief` (PDF/CSV/JSON/map), `recovery` (Homeowner Recovery Gap) and `update` (daily job).
Key design decisions:

- **County and tract level only.** No property-level scores, to avoid the accuracy disputes that
  led a major listings site to withdraw property climate scores in 2025.
- **Geography harmonization.** Connecticut legacy counties are mapped to planning regions with
  home-weighted town crosswalks; retired county FIPS codes are remapped.
- **Applicable insurance.** Flood damage counts as uninsured unless the household has flood
  insurance, because standard homeowners policies exclude flood.
- **Counts over dollars.** Recent FEMA records report verified loss as standardized amounts, so
  briefs use household counts and flag dollar figures.
- **API robustness.** Keyset pagination and sequential requests respect OpenFEMA rate limits and
  avoid timeouts on large disasters.
- **Validation as tests.** Tests check dataset invariants, known events (e.g. Hurricane Harvey
  claims in Harris County) and the Recovery Gap rules on synthetic records.

Aggregated Recovery Gap totals reproduce FEMA's separately published owner totals exactly for
DR-4955-FL and DR-4828-FL (owner registrations and repair awards).

# Research impact statement

TODO: replace with realized impact at submission time (publications using the dataset, external
users, citations of the Zenodo DOI, press use, users' letters). Do not include aspirational use.

# AI usage disclosure

TODO (required by JOSS): tools and versions (Claude, Anthropic, via Claude Code, December 2026),
where used (code, tests, documentation, paper drafting), nature and scope of assistance, and the
author's confirmation that they reviewed, edited and validated all AI-assisted outputs and made the
core design decisions. See AI_USAGE.md.

# Acknowledgements

TODO.

# References
