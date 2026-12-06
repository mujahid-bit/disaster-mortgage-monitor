# AI usage disclosure (DRAFT — the maintainer must review and edit before publishing)

Journals such as the Journal of Open Source Software require an explicit statement of how
generative AI was used. This draft records what happened; edit it to reflect your own role
accurately.

**Tools.** Claude (Anthropic), model Claude Opus 5.5, used through Claude Code, December 2026.

**Where it was used.**
- Software: most of the Python code in `dmim/` (data download, dataset build, briefs, Homeowner
  Recovery Gap), the tests and the GitHub workflows were drafted by the AI assistant.
- Documentation: README, METHOD, DATA_DICTIONARY and CHANGELOG were drafted by the assistant.
- Research design: the project concept, choice of users and recommendation came from a research
  report prepared for the maintainer; the maintainer chose the scope (dataset + briefs), the
  hosting and the name.

**Human role (maintainer to confirm and expand).**
- Problem framing: disaster exposure and mortgage default, from the maintainer's research.
- Key decisions: [list the decisions you made, e.g. scope, county-level only, no property scores,
  which measures to publish, how to define "stranded" homeowners].
- Review and validation: [describe how you reviewed the code and checked the outputs, e.g. the
  match against FEMA's published owner totals for DR-4955-FL and DR-4828-FL].

**Confirmation of review.** [To be completed by the maintainer after reviewing the code and
outputs.]
