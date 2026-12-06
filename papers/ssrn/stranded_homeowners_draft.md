---
title: "Stranded Homeowners: Measuring Uninsured, Unrepaired Disaster Damage and Mortgage Risk from FEMA Registrations in Near Real Time"
author: "Mujahid Merchant, Independent Researcher, Columbus, Ohio (ORCID 0009-0007-3378-180X)"
date: "Working paper draft, December 2026"
status: "DRAFT for author review. Drafted with an AI assistant (see AI disclosure). Every number, claim and reference must be checked by the author before posting. References were checked on 2026-12-06; the author should still open each one."
---

## Abstract

Mortgage delinquencies caused by natural disasters become visible in servicer data one to three
months after an event, too late for early outreach. This paper shows that FEMA's household-level
Individuals and Households Program registrations, published as open data and refreshed daily,
identify the homeowners most exposed to post-disaster payment distress within days. I define
*stranded homeowners* as owner-occupants of primary residences whose homes FEMA inspectors found
damaged and in need of repair to be habitable, who report no insurance applicable to the damage
(flood damage without flood insurance counts as uninsured), and who have received no FEMA repair
or replacement award. Applying the measure to Hurricane Helene in Florida (DR-4828-FL, 320,064
registrations) and Hurricane Isaias in Florida (DR-4955-FL, 51,542 registrations), I find that
49% and 66% of damaged owner-occupied homes, respectively, had no applicable insurance. In Helene,
72% of uninsured owner damage was flood damage without flood insurance. Helene left 3,098 stranded
owners (an estimated 1,259 with a mortgage) and Isaias 1,014 (an estimated 546), as of the data
dates. Stranded owners are concentrated: 10% of affected census tracts hold 80% of Helene's
stranded owners. Low-income households account for 17% of insured damaged owners but 47% of
uninsured damaged owners. Aggregates reproduce FEMA's separately published owner totals exactly.
I release the measure as open software and tract-level data so lenders, servicers, housing
counselors and agencies can target forbearance and recovery outreach before delinquencies appear.

**Keywords:** natural disasters, mortgage default, flood insurance, FEMA, housing finance, climate risk

**JEL:** G21, G22, Q54, R31

## 1. Introduction

Federal disaster declarations are frequent: USAFacts counts 133 in 2026 through September, above the five-year average (USAFacts, 2026).
After each one, lenders, mortgage servicers, housing counselors and state housing agencies face the
same question: which homeowners are about to fall behind on their mortgages, and where?

The answer arrives late. Delinquency shows up in servicer data only after payments are missed, and
industry analyses report that delinquency probabilities rise within one to three months of an
event: about 21% after hurricanes, 18% after floods and roughly 250% after wildfires (ICE, 2025).
By the time these patterns appear, the window for preventive outreach (forbearance, repair
financing, insurance claims help) has partly closed.

Existing public tools describe *exposure* before an event. FHFA's Mortgage Loan and Natural
Disaster Dashboard overlays tract-level mortgage counts on FEMA National Risk Index expected losses
(FHFA, 2024), and the University of Maryland's Mortgage Natural Hazard Analyzer links loans to
hazard scores (UMD, 2025). Research using modeled flood damage finds that about two thirds of flood damage to homes
in seven North Carolina floods was uninsured (Fitzmaurice et al., 2026). None of these measures
*observed* damage and insurance status for affected households, after the event, at the speed at
which disaster recovery decisions are made.

This paper fills that gap with a source that has been public but, to my knowledge, not used this
way: FEMA's Individuals and Households Program (IHP) Valid Registrations dataset. Each record is an
anonymized household that applied for assistance, with ownership, self-reported homeowners and
flood insurance, FEMA inspection outcomes (verified real-property loss, habitability, destruction),
awards, income band and 2020 census block group. FEMA refreshes the data daily.

I make three contributions. First, I define a transparent, reproducible measure of stranded
homeowners, distinguishing the insurance that applies to the damage from insurance in general.
Second, I validate the measure against FEMA's independent aggregate publication. Third, I document
the measure's patterns for two hurricanes and release open software that computes it for any
declaration with Individual Assistance, updated daily.

The paper complements my earlier work estimating the causal effect of federally declared
disasters on mortgage default with loan-level data and causal machine learning (Merchant, 2026).
That work measures how much default risk rises after a disaster; the measure here identifies,
within days, which homeowners and neighborhoods are most likely to carry that risk.

## 2. Data

**FEMA IHP Valid Registrations v2.** One record per registered household (OpenFEMA, 2026). I use
ownership (`ownRent`), primary residence, homeowners and flood insurance flags, flood damage,
destroyed, FEMA real-property verified loss (`rpfvl`), repair and replacement awards, unmet
real-property need, habitability repairs required, gross income band, census block group and
application date. Downloads use keyset pagination over the public API.

**Census ACS 2020-2024 5-year, table B25081 (Mortgage Status).** Share of owner-occupied homes with
a mortgage by census tract and county.

**FEMA Housing Assistance Program Data — Owners v2.** FEMA's own ZIP-level aggregates of owner
registrations, inspections and awards; used only for validation.

**Events.** Hurricane Helene, Florida (DR-4828-FL; incident began September 23, 2024; registrations
August 29, 2024 to January 7, 2025 as published) and Hurricane Isaias, Florida (DR-4955-FL; incident
began October 6, 2026; registrations through December 6, 2026, still open).

## 3. Measures

The population is owner-occupied primary residences.

- **Damaged:** FEMA-verified real-property loss greater than zero.
- **Applicable insurance:** flood insurance if the damage involved flooding, because standard
  homeowners policies exclude flood; otherwise homeowners or flood insurance.
- **Uninsured damaged:** damaged with no applicable insurance.
- **Needs repair:** inspection found repairs required for habitability, or the home was destroyed.
- **Stranded:** uninsured damaged, needs repair, and no FEMA repair or replacement award to date.
- **Low income:** household income band of $30,000 or less.
- **Estimated mortgaged:** counts multiplied by the tract's ACS mortgage share.

Two design choices deserve comment. The applicable-insurance rule matters: in Helene, 72% of
uninsured damaged owners had flood damage without flood insurance, many of whom held homeowners
policies that would not pay for it. And the measure uses household counts rather than dollars,
because in 2026 declarations FEMA records verified loss as a small set of standardized amounts
(e.g., $7,500 and $15,000) rather than measured repair costs; Helene (2024) records carry measured
amounts.

## 4. Validation

Aggregating the household records reproduces FEMA's independently published owner totals:

| | DR-4955-FL (ours / FEMA) | DR-4828-FL (ours / FEMA) |
|---|---|---|
| Owner registrations | 29,324 / 29,324 | 169,837 / 169,837 |
| Repair and replacement awards | $43.59M / $43.59M | $301.64M / $301.64M |
| Inspections | 14,771 / 14,776 | 72,974 / 73,126 |

Inspection counts differ by under 0.3% because the measure is restricted to primary residences.

## 5. Results

**Table 1. Homeowner recovery gap, owner-occupied primary residences**

| | Helene, FL (2024) | Isaias, FL (2026) |
|---|---|---|
| Registrations (all) | 320,064 | 51,542 |
| Owner registrations (primary residence) | 165,383 | 29,098 |
| Damaged | 51,644 | 6,997 |
| Uninsured damaged | 25,378 (49%) | 4,616 (66%) |
| Flood-damaged, no flood insurance | 18,362 | 269 |
| Stranded | 3,098 | 1,014 |
| Stranded, low income | 1,544 (50%) | 557 (55%) |
| Estimated stranded with a mortgage | 1,259 | 546 |
| Census tracts with owner registrations | 1,864 | 247 |

**Insurance gaps are large and event-specific.** Half of Helene's damaged owner-occupied homes and
two thirds of Isaias's had no applicable insurance. The mechanism differs: Helene's uninsured
damage was mostly flood without flood insurance (storm surge on the Gulf coast), while Isaias's was
mostly non-flood damage to homes without homeowners coverage.

**Stranded owners are concentrated.** In Helene, the 10% of tracts with the most stranded owners
hold 80% of them; in Isaias, 43%. Pinellas County alone had 19,172 damaged owner homes and 611
stranded owners; Pasco 470; Hillsborough 364. In Isaias, Escambia (418) and Santa Rosa (363)
account for 77% of stranded owners. This concentration is what makes the measure useful for
targeting.

**Insurance gaps fall on lower-income households.** In Helene, households with income of $30,000
or less are 17% of insured damaged owners but 47% of uninsured damaged owners and 50% of stranded
owners. In Isaias the corresponding shares are 41% of all damaged, 53% of uninsured damaged and 55%
of stranded owners.

## 6. Implications for mortgage risk and policy

Stranded owners combine the three conditions most associated with post-disaster default: physical
damage that makes the home unlivable, no insurance proceeds, and no federal repair grant. They are
visible in FEMA data within days of the declaration, while delinquency appears in servicer data
weeks later. Because the measure is published at census-tract level, it can be joined to servicer
portfolios, credit union membership areas and housing counseling service areas without exchanging
any personal data.

Practical uses include: prioritizing forbearance and loss-mitigation outreach by servicers;
targeting housing counselors and repair programs to tracts with many stranded owners; informing
state housing finance agencies about exposure in their own portfolios; and, for policymakers,
quantifying the flood-insurance gap for owners who *were* damaged, rather than for all homes in a
flood zone. Taxpayers have a direct stake: Fannie Mae alone owned or guaranteed an estimated 25% of US
single-family mortgage debt outstanding at the end of 2024 (Fannie Mae, 2025), and Freddie Mac
and Ginnie Mae guarantee a large further share.

## 7. Limitations

Registrations cover only households that applied to FEMA; non-applicants are missing. Insurance
status is self-reported, and settlement amounts are not observed. "Stranded" describes the data
date; some owners will receive later awards, so counts for open disasters should be tracked over
time. The mortgage estimate assumes registrants share their tract's mortgage rate; because
registrants skew lower-income, it is likely an upper bound. The measure is descriptive. Linking
stranded counts to subsequent tract-level delinquency is the natural next step and is left for
future work using loan-level performance data.

## 8. Conclusion

Open FEMA data already contain an early, observed signal of which homeowners will struggle to
repair and to pay after a disaster. Defined carefully, distinguishing insurance that applies from
insurance in general, and validated against FEMA's own totals, the stranded-homeowner measure can
be produced for every declaration with Individual Assistance, daily, at census-tract level. I
release the software and data openly to support faster, better-targeted recovery and mortgage
outreach.

## Data and code availability

Software and data: Disaster Mortgage Impact Monitor, v0.2.0, MIT (code) and CC BY 4.0 (data).
GitHub: https://github.com/mujahid-bit/disaster-mortgage-monitor. Zenodo DOI: https://doi.org/10.5281/zenodo.24905308. Only aggregated counts are published.

## AI disclosure

This draft and the accompanying software were prepared with the assistance of Claude (Anthropic),
an AI assistant, which drafted code, ran the analyses and drafted the text. The author [confirm:
framed the research question, made the design decisions, reviewed the code and outputs, verified
all figures and references, and takes full responsibility for the content].

## References

- FEMA (2026). OpenFEMA Dataset: Individuals and Households Program — Valid Registrations, v2. https://www.fema.gov/openfema-data-page/individuals-and-households-program-valid-registrations-v2
- FEMA (2026). OpenFEMA Dataset: Housing Assistance Program Data — Owners, v2.
- FHFA (2024). Mortgage Loan and Natural Disaster Dashboard. https://www.fhfa.gov/news/news-release/fhfa-releases-mortgage-loan-and-natural-disaster-dashboard
- Hopkins, C., Marr, A. and Wilson, N. (2024). How Does Mortgage Performance Vary Across Borrower Demographics Following a Hurricane? FHFA Working Paper 24-09. https://www.fhfa.gov/research/papers/wp2409
- ICE (2025). Climate risk is reshaping the U.S. housing market (blog) and ICE Climate Risk Housing whitepaper. https://mortgagetech.ice.com/blog/climate-risk-is-reshaping-us-housing-market
- Congressional Research Service (2024). FEMA Individual Assistance Grants for Disaster Survivors: Summary of Data and Analysis, R48310. November 5, 2024. https://www.congress.gov/crs-product/R48310
- University of Maryland Smith School, Smith Enterprise Risk Consortium (2025). Mortgage Natural Hazard Analyzer (launched October 24, 2025). https://www.rhsmith.umd.edu/centers-initiatives/smith-enterprise-risk-consortium/mortgage-analyzer
- Fitzmaurice, K. P., Garcia, H. M., Sebastian, A., Thomson, H., Zeff, H. B. and Characklis, G. W. (2026). Flood risks to the financial stability of residential mortgage borrowers: an integrated modeling approach. Natural Hazards and Earth System Sciences 26, 675-701. https://doi.org/10.5194/nhess-26-675-2026
- Fannie Mae (2025). Form 8-K, exhibit 99.2: share of single-family mortgage debt outstanding owned or guaranteed, as of December 31, 2024. https://www.sec.gov/Archives/edgar/data/310522/000031052225000236/a125exhibit992.htm
- Kousky, C., Palim, M. and Pan, Y. Flood Damage and Mortgage Credit Risk: A Case Study of Hurricane Harvey. Journal of Housing Research. https://www.fanniemae.com/research-and-insights/publications/flood-damage-mortgage-credit-risk-hurricane-harvey
- Merchant, M. (2026). Causal Machine Learning for Climate-Adjusted Mortgage Default Risk. SSRN Working Paper 6759885. https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6759885 [author: confirm year]
- Merchant, M. (2026). Disaster Mortgage Impact Monitor, v0.2.0 [data set and software]. Zenodo. https://doi.org/10.5281/zenodo.24905308
- US Census Bureau. American Community Survey 2020-2024 5-year estimates, table B25081.
- USAFacts (2026). How many disasters are declared in the US? (data through September 2026). https://usafacts.org/answers/how-many-disasters-are-declared-in-the-us/country/united-states/
