Put the project's own delinquency estimates here as `uplift_ranges.csv`:

    incident_category,uplift_low,uplift_high,source
    hurricane,0.10,0.25,"Merchant (2027), causal estimate, Freddie Mac loan-level data"

Values are relative increases (0.10 = +10%). Publish only aggregated estimates, never loan-level data.
When this file exists, briefs use it instead of the external benchmarks. See docs/METHOD.md section 5.
