# Next steps — done and to do

Updated 2026-12-06. Items marked **YOU** need your accounts or your judgment.

## Done

- [x] Open county dataset v0.2.0 (3,232 counties; county-year panel since 1980; declaration table)
- [x] One-page briefs for any declaration; daily `update` command
- [x] Homeowner Recovery Gap (stranded homeowners by census tract), validated against FEMA's
      published owner totals for DR-4955-FL and DR-4828-FL
- [x] Docs: README, METHOD, DATA_DICTIONARY, CHANGELOG, CONTRIBUTING
- [x] Licenses (MIT code, CC BY 4.0 data), CITATION.cff, .zenodo.json
- [x] GitHub workflows: daily update, tests on every push (not yet run; need GitHub)
- [x] ICE delinquency benchmarks confirmed at the source and cited
- [x] Git repository initialized, all files staged (no commit yet, see below)
- [x] Drafts: SSRN working paper (papers/ssrn), JOSS paper (papers/joss), AI disclosure (AI_USAGE.md)
- [x] Outreach email templates and log (outreach/)

## This week: publish

1. **YOU** Choose the name/email for commits (GitHub's private "noreply" address is recommended so
   your email isn't public). Then the first commit can be made.
2. **YOU** Create a GitHub account (if needed) and a **public** repository named
   `disaster-mortgage-monitor`. Push the code (commands will be given once it exists).
3. **YOU** Create an ORCID iD at orcid.org if you don't have one; add it to `CITATION.cff` and
   `.zenodo.json`.
4. **YOU** Sign in to zenodo.org with GitHub, switch on the repository, then create a GitHub release
   `v0.2.0`. Zenodo issues the DOI automatically. Records can't be deleted, so practise first on
   sandbox.zenodo.org if unsure. Add the DOI to README and CITATION.cff.
5. Check that the GitHub Actions "Tests" and "Daily update" workflows pass.

## Weeks 2-4: users

6. **YOU** Read and edit `AI_USAGE.md` so it describes your role accurately.
7. **YOU** Ask one practitioner (housing counselor or credit union risk officer) to read a brief.
8. **YOU** Send briefs after each new disaster using `outreach/email_templates.md`; log everything in
   `outreach/log.csv`.

## Month 1-2: papers

9. **YOU** Review the SSRN draft: check every [verify] reference, every number and the AI disclosure;
   post on SSRN.
10. Data paper (e.g. Data in Brief; charges a publication fee, about $500-700, check current rate).

## Mid-2027: JOSS

11. JOSS requires the repository to be **public with active development for more than six months**,
    with releases, issues/pull requests, tests and CI, and evidence of research use. Keep committing
    and releasing regularly (e.g. monthly) and answer issues. Then update and submit
    `papers/joss/paper.md` (750-1750 words, AI usage disclosure required).

## Ongoing: evidence (monthly, dated)

- Screenshots: Zenodo views/downloads, GitHub stars/forks/traffic
- Google Scholar alert on the DOI
- PDFs of press articles using the numbers; user emails describing use
- Report only real numbers; your attorney decides how to present them

## Product roadmap

- Public map site on GitHub Pages (briefs index, county map)
- Replace ICE benchmarks with your own causal estimates (`data/model/uplift_ranges.csv`)
- Track stranded-owner counts over time for open disasters
