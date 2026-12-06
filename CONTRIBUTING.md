# Contributing

Thank you for helping improve the Disaster Mortgage Impact Monitor.

## Reporting problems

Open a GitHub issue. Useful reports include the declaration id (e.g. DR-4955-FL), the command
you ran, and what you expected. If a number in a brief looks wrong, say which one and why; data
corrections are the most valuable contributions.

## Suggesting changes

1. Fork the repository and create a branch.
2. Set up: `python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`
3. Build the data: `.venv/bin/python -m dmim fetch && .venv/bin/python -m dmim build`
4. Run the tests: `.venv/bin/python -m pytest -q`
5. Open a pull request describing the change. Changes to a method must update docs/METHOD.md
   and CHANGELOG.md.

## Principles

- Public data only. Never add loan-level or household-level records to the repository; publish
  aggregates only.
- County or census-tract level only. No property-level scores.
- Every published number must be traceable to a dated source (see data/raw/manifest.json).

## Support

The maintainer aims to respond to issues within two weeks. For data-use questions from lenders,
housing counselors, agencies or journalists, open an issue titled "Data use: <organization>".
