"""Generate a one-page Disaster Mortgage Impact brief for one or more FEMA declarations.

    python -m dmim brief DR-4955-FL DR-4963-AL --name "Hurricane Isaias (2026)"

Writes briefs/<slug>/: brief.pdf, counties.csv, summary.json, map.png
"""
import json
import math
import sys
import re
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from .config import (BRIEFS, DATASET_VERSION, PROCESSED, RAW, SOURCES, UPLIFT_BENCHMARK_SOURCE,
                     UPLIFT_BENCHMARKS)
from .sources import load_manifest

MODEL_UPLIFT = PROCESSED.parent / "model" / "uplift_ranges.csv"


# ---------------------------------------------------------------- formatting

def fmt_int(x):
    return "n/a" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{int(round(x)):,}"


def fmt_pct(x, digits=1):
    return "n/a" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x * 100:.{digits}f}%"


def fmt_usd(x):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "n/a"
    for div, suf in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if abs(x) >= div:
            return f"${x / div:.1f}{suf}"
    return f"${x:,.0f}"


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


# ---------------------------------------------------------------- data

def load_inputs():
    prof = pd.read_csv(PROCESSED / "county_profile.csv", dtype={"fips": str})
    decl = pd.read_csv(PROCESSED / "declaration_counties.csv", dtype={"fips": str},
                       parse_dates=["incident_begin", "incident_end", "declaration_date"])
    claims = pd.read_parquet(PROCESSED / "_claims_since_2000.parquet")
    return prof, decl, claims


def uplift_for(category):
    """Return (low, high, source_label, is_own_estimate) for an incident category, or None."""
    if MODEL_UPLIFT.exists():
        m = pd.read_csv(MODEL_UPLIFT)
        row = m[m["incident_category"] == category]
        if len(row):
            r = row.iloc[0]
            return float(r["uplift_low"]), float(r["uplift_high"]), str(r["source"]), True
    b = UPLIFT_BENCHMARKS.get(category)
    if b:
        return b["uplift"], b["uplift"], f"{UPLIFT_BENCHMARK_SOURCE}; {b['label']}", False
    return None


def build_brief_data(declaration_ids, prof, decl, claims):
    ids = [d.upper() for d in declaration_ids]
    sel = decl[decl["declaration_id"].isin(ids)]
    missing = sorted(set(ids) - set(sel["declaration_id"]))
    if missing:
        raise SystemExit(f"Unknown declaration id(s): {', '.join(missing)}")
    sel_in = sel[sel["in_spine"]]

    decls = (sel.groupby("declaration_id")
                .agg(title=("declaration_title", "first"), state=("state", "first"),
                     incident_type=("incident_type", "first"), category=("incident_category", "first"),
                     begin=("incident_begin", "min"), end=("incident_end", "max"),
                     declared=("declaration_date", "min"), ia=("ia_program", "max"),
                     counties=("fips", "nunique"))
                .reset_index())

    # One row per county; area_weight < 1 only for CT planning regions partly overlapping a declared county.
    cw = sel_in.groupby("fips").agg(area_weight=("area_weight", "max"),
                                    declarations=("declaration_id", lambda s: ", ".join(sorted(set(s)))))
    c = prof.merge(cw, left_on="fips", right_index=True)

    c["sfha_uninsured"] = (c["nfip_sfha_structures"] - c["nfip_sfha_policies"]).clip(lower=0)

    # NFIP claims during the incident window (begin to end + 30 days), from the latest claims file.
    begin = sel["incident_begin"].min()
    end = sel["incident_end"].max()
    end = (end if pd.notna(end) else begin) + pd.Timedelta(days=30)
    ev = claims[claims["fips"].isin(c["fips"]) & claims["dateOfLoss"].between(begin, end)]
    ev_by = ev.groupby("fips").agg(event_claims=("n", "sum"), event_paid=("paid", "sum"))
    c = c.merge(ev_by, left_on="fips", right_index=True, how="left")
    c[["event_claims", "event_paid"]] = c[["event_claims", "event_paid"]].fillna(0)

    # Counts are scaled by area_weight (< 1 only for CT planning regions partly inside the declared area).
    aw = c["area_weight"].fillna(1.0)

    def S(col):
        return float((c[col] * aw).sum())

    def ratio(a, b):
        return a / b if b else float("nan")

    def wavg(col, w="acs_owner_occupied"):
        m = c[col].notna() & c[w].notna()
        return float(np.average(c.loc[m, col], weights=c.loc[m, w])) if m.any() and c.loc[m, w].sum() > 0 else float("nan")

    manifest = load_manifest()
    claims_asof = manifest.get("nfip_claims", {}).get("retrieved_utc", "")[:10]
    category = decls["category"].mode().iat[0]
    uplift = uplift_for(category)

    totals = {
        "counties": int(len(c)),
        "states": sorted(sel["state"].unique().tolist()),
        "owner_occupied": S("acs_owner_occupied"),
        "with_mortgage": S("acs_with_mortgage"),
        "with_mortgage_moe": float(np.sqrt(((c["acs_with_mortgage_moe"].fillna(0) * aw) ** 2).sum())),
        "mortgage_share": ratio(S("acs_with_mortgage"), S("acs_owner_occupied")),
        "res_structures": S("nfip_res_structures"),
        "nfip_policies": S("nfip_res_policies"),
        "nfip_penetration": ratio(S("nfip_res_policies"), S("nfip_res_structures")),
        "sfha_structures": S("nfip_sfha_structures"),
        "sfha_uninsured": S("sfha_uninsured"),
        "sfha_uninsured_share": ratio(S("sfha_uninsured"), S("nfip_sfha_structures")),
        "nonrenewal_2018": wavg("nonrenewal_rate_2018"),
        "nonrenewal_2023": wavg("nonrenewal_rate_2023"),
        "eal_building": S("nri_eal_building_usd"),
        "high_risk_counties": int(c["nri_risk_rating"].isin(["Very High", "Relatively High"]).sum()),
        "decl_last10y_median": float(c["decl_last10y"].median()),
        "nfip_claims_last10y": S("nfip_claims_last10y"),
        "nfip_paid_last10y": S("nfip_paid_last10y_usd"),
        "event_claims": float(c["event_claims"].sum()),
        "event_paid": float(c["event_paid"].sum()),
        "event_window": [str(begin.date()), str(end.date())],
        "claims_data_asof": claims_asof,
        "partial_ct_regions": int((c["area_weight"] < 1).sum()),
        "outside_coverage": sorted(sel.loc[~sel["in_spine"], "designated_area"].unique().tolist()),
    }
    return {"declarations": decls, "counties": c, "totals": totals, "category": category, "uplift": uplift,
            "manifest": manifest}


# ---------------------------------------------------------------- map

def draw_map(counties, path):
    import geopandas as gpd
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    g = gpd.read_file(RAW / SOURCES["county_shapes"]["file"])
    states = counties["fips"].str[:2].unique()
    g = g[g["STATEFP"].isin(states)].to_crs(5070)
    g = g.merge(counties[["fips", "acs_with_mortgage"]], left_on="GEOID", right_on="fips", how="left")
    declared = g["fips"].notna()

    fig, ax = plt.subplots(figsize=(8.0, 3.4), dpi=200)
    if (~declared).any():
        g[~declared].plot(ax=ax, color="#eceff3", edgecolor="#ffffff", linewidth=0.4)
    g[declared].plot(ax=ax, column="acs_with_mortgage", cmap="Blues", edgecolor="#ffffff", linewidth=0.4,
                     legend=True, vmin=0,
                     legend_kwds={"label": "Mortgaged homes per declared county", "shrink": 0.45,
                                  "orientation": "horizontal", "pad": 0.02, "aspect": 40,
                                  "format": matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}")})
    g.dissolve("STATEFP").boundary.plot(ax=ax, color="#7a8796", linewidth=0.6)
    # Zoom to the declared counties with a margin, keeping a wide aspect.
    x0, y0, x1, y1 = g[declared].total_bounds
    pad = max(x1 - x0, y1 - y0) * 0.25
    cx, cy, w = (x0 + x1) / 2, (y0 + y1) / 2, max(x1 - x0, (y1 - y0) * 2.2) + 2 * pad
    ax.set_xlim(cx - w / 2, cx + w / 2)
    ax.set_ylim(cy - w / 4.4, cy + w / 4.4)
    ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


# ---------------------------------------------------------------- PDF

def write_pdf(data, name, path, map_png):
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    NAVY = colors.HexColor("#0b3a5b")
    LIGHT = colors.HexColor("#e9f0f6")
    t, decls, c = data["totals"], data["declarations"], data["counties"]

    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Title"], fontSize=17, leading=20, textColor=NAVY, alignment=TA_LEFT, spaceAfter=2)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=11.5, leading=14, textColor=NAVY, spaceBefore=8, spaceAfter=3)
    body = ParagraphStyle("b", parent=ss["BodyText"], fontSize=8.8, leading=11.2)
    small = ParagraphStyle("s", parent=body, fontSize=7.2, leading=9, textColor=colors.HexColor("#4a5563"))
    kpi_n = ParagraphStyle("kn", parent=body, fontSize=15, leading=17, textColor=NAVY, fontName="Helvetica-Bold")
    kpi_l = ParagraphStyle("kl", parent=body, fontSize=7.6, leading=9.2)

    built = datetime.now(timezone.utc).strftime("%B %d, %Y")
    story = []
    story.append(Paragraph(f"Disaster Mortgage Impact Brief: {name}", h1))
    dl = "; ".join(f"{r.declaration_id} ({r.incident_type}, declared {r.declared:%b %d, %Y}, {r.counties} counties)"
                   for r in decls.itertuples())
    story.append(Paragraph(f"{dl}. Incident period begins {pd.Timestamp(decls['begin'].min()):%b %d, %Y}. "
                           f"Brief generated {built} from open dataset v{DATASET_VERSION}.", small))
    story.append(Spacer(1, 6))

    # Key numbers
    kpis = [
        (fmt_int(t["with_mortgage"]), f"owner-occupied homes with a mortgage in {t['counties']} declared counties "
                                      f"(±{fmt_int(t['with_mortgage_moe'])}, ACS 2020-24)"),
        (fmt_pct(t["sfha_uninsured_share"], 0), f"of residential structures in FEMA high-risk flood zones have no "
                                               f"NFIP policy ({fmt_int(t['sfha_uninsured'])} homes)"),
        (fmt_pct(t["nonrenewal_2023"], 2), f"homeowners insurance non-renewal rate in 2023, "
                                          f"vs {fmt_pct(t['nonrenewal_2018'], 2)} in 2018"),
        (f"{t['high_risk_counties']} of {t['counties']}", "counties rated Relatively or Very High risk by "
                                                          "FEMA's National Risk Index"),
    ]
    kt = Table([[Paragraph(n, kpi_n) for n, _ in kpis], [Paragraph(l, kpi_l) for _, l in kpis]],
               colWidths=[1.82 * inch] * 4)
    kt.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), LIGHT), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("LINEAFTER", (0, 0), (-2, -1), 2, colors.white),
                            ("TOPPADDING", (0, 0), (-1, 0), 6), ("BOTTOMPADDING", (0, 1), (-1, 1), 6)]))
    story.append(kt)

    # Delinquency
    story.append(Paragraph("Expected effect on mortgage payments", h2))
    u = data["uplift"]
    if u:
        lo, hi, src, own = u
        rng = f"+{lo * 100:.0f}%" if lo == hi else f"+{lo * 100:.0f}% to +{hi * 100:.0f}%"
        label = "Our estimate" if own else "Benchmark (not yet our estimate)"
        story.append(Paragraph(
            f"<b>{label}: {rng}</b> relative increase in the short-term probability of delinquency for loans that were "
            f"current before the event, across {fmt_int(t['with_mortgage'])} mortgaged homes in the declared counties. "
            f"Source: {src}.", body))
    else:
        story.append(Paragraph("No delinquency estimate is published for this incident type yet.", body))
    if not data.get("recovery"):
        story.append(Paragraph(
        f"Flood insurance matters here: only {fmt_pct(t['nfip_penetration'], 1)} of all residential structures in these "
        f"counties carry an NFIP policy. Uninsured flood damage is the main path from a disaster to missed mortgage payments.",
        body))

    # Homeowner recovery gap (FEMA household registrations), when available
    rg = data.get("recovery")
    if rg and rg["owners_damaged"] > 0:
        story.append(Paragraph("Homeowners left without repair funds", h2))
        scope = ""
        if rg.get("declarations_without_registrations"):
            scope = (f" (covers {', '.join(rg['declarations_covered'])}; "
                     f"{', '.join(rg['declarations_without_registrations'])} has no household assistance)")
        story.append(Paragraph(
            f"FEMA assistance registrations through {rg['latest_application']}{scope}: <b>{fmt_int(rg['owners_damaged'])}</b> "
            f"owner-occupied primary homes have FEMA-verified damage, and {fmt_pct(rg['uninsured_share_of_damaged'], 0)} of "
            f"them had no insurance covering that damage ({fmt_int(rg['owners_flood_damage_no_flood_ins'])} flood-damaged "
            f"homes without flood insurance). <b>{fmt_int(rg['owners_stranded'])} uninsured owners</b> need repairs to make "
            f"their home livable and have received no FEMA repair award so far; {fmt_int(rg['owners_stranded_low_income'])} "
            f"of them report household income of $30,000 or less. An estimated <b>{fmt_int(rg['est_mortgaged_stranded'])}</b> "
            f"have a mortgage (tract mortgage rates applied). These households are the most likely to fall behind on payments. "
            f"Tract-level counts: recovery_tracts.csv.", body))

    # Map
    story.append(Image(str(map_png), width=6.6 * inch, height=(2.1 if data.get("recovery") else 2.45) * inch, kind="proportional"))

    # History
    story.append(Paragraph("Context before this event", h2))
    ev = (f" NFIP claims with a date of loss in the incident window so far: {fmt_int(t['event_claims'])} "
          f"({fmt_usd(t['event_paid'])} paid; claims data retrieved {t['claims_data_asof']}, recent events are incomplete)."
          if t["event_claims"] > 0 else
          f" No NFIP claims for this incident appear yet in the claims file retrieved {t['claims_data_asof']}.")
    story.append(Paragraph(
        f"Median declared county had {t['decl_last10y_median']:.0f} federal disaster declarations in the past 10 years. "
        f"NFIP paid {fmt_usd(t['nfip_paid_last10y'])} on {fmt_int(t['nfip_claims_last10y'])} claims in these counties over "
        f"the same period. FEMA's National Risk Index puts expected annual building losses at "
        f"{fmt_usd(t['eal_building'])} across these counties." + ev, body))

    # County table
    story.append(Paragraph("Declared counties, largest mortgage exposure first", h2))
    top = c.sort_values("acs_with_mortgage", ascending=False).head(5 if data.get("recovery") else 7)
    hdr = ParagraphStyle("th", parent=body, fontSize=7.2, leading=8.6, textColor=colors.white, fontName="Helvetica-Bold")
    rows = [[Paragraph(h, hdr) for h in ["County", "State", "Mortgaged homes", "NFIP coverage: all homes / high-risk zone",
                                         "Insurance non-renewal 2023", "NRI risk rating", "Federal declarations, past 10 years"]]]
    for r in top.itertuples():
        rows.append([r.county_name + ("*" if r.area_weight < 1 else ""), r.state_abbr, fmt_int(r.acs_with_mortgage),
                     f"{fmt_pct(r.nfip_penetration_rate)} / {fmt_pct(min(r.nfip_penetration_rate_sfha, 1) if pd.notna(r.nfip_penetration_rate_sfha) else float('nan'), 0)}",
                     fmt_pct(r.nonrenewal_rate_2023, 2), r.nri_risk_rating or "", fmt_int(r.decl_last10y)])
    ct = Table(rows, colWidths=[1.55 * inch, 0.45 * inch, 0.85 * inch, 1.3 * inch, 0.95 * inch, 1.15 * inch, 1.0 * inch], repeatRows=1)
    ct.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY), ("FONTSIZE", (0, 0), (-1, -1), 7.4),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, LIGHT]), ("ALIGN", (2, 1), (4, -1), "RIGHT"),
        ("ALIGN", (6, 1), (6, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]))
    story.append(ct)
    more = len(c) - len(top)
    notes = []
    if more > 0:
        notes.append(f"{more} more counties in counties.csv.")
    if t["partial_ct_regions"]:
        notes.append("* Connecticut planning region only partly inside the declared legacy counties.")
    if t["outside_coverage"]:
        notes.append("Not covered (outside the county dataset): " + ", ".join(t["outside_coverage"]) + ".")
    if notes:
        story.append(Paragraph(" ".join(notes), small))

    # Sources
    m = data["manifest"]
    short = {"declarations": "OpenFEMA Disaster Declarations v2", "acs_mortgage": "Census ACS 2020-24 table B25081",
             "nfip_penetration": "OpenFEMA NFIP Residential Penetration Rates", "nfip_claims": "OpenFEMA NFIP Claims v3",
             "nri": "FEMA National Risk Index v1.20", "nonrenewals": "Senate Budget Committee non-renewals 2018-23"}
    dates = sorted({m.get(k, {}).get("retrieved_utc", "")[:10] for k in short})
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        f"<b>Sources</b> (retrieved {', '.join(dates)}): {'; '.join(short.values())}. "
        "<b>Method:</b> county-level only, no property-level scores. Non-renewal rate weighted by owner-occupied homes. "
        "NFIP coverage = FEMA residential policies / FEMA residential structures. Delinquency figures are relative changes, "
        "not forecasts of counts. Full method in docs/METHOD.md. Data CC BY 4.0, code MIT. "
        "Disaster Mortgage Impact Monitor.", small))

    doc = SimpleDocTemplate(str(path), pagesize=letter, leftMargin=0.6 * inch, rightMargin=0.6 * inch,
                            topMargin=0.45 * inch, bottomMargin=0.4 * inch,
                            title=f"Disaster Mortgage Impact Brief: {name}", author="Disaster Mortgage Impact Monitor")
    doc.build(story)


# ---------------------------------------------------------------- entry point

def make_brief(declaration_ids, name=None, recovery=True):
    prof, decl, claims = load_inputs()
    data = build_brief_data(declaration_ids, prof, decl, claims)
    d = data["declarations"]
    if not name:
        title = d["title"].iat[0].title()
        name = f"{title} ({', '.join(sorted(d['state'].unique()))}, {pd.Timestamp(d['begin'].min()).year})"
    out = BRIEFS / slugify(name)
    out.mkdir(parents=True, exist_ok=True)

    data["recovery"] = None
    if recovery:
        from .recovery import run as recovery_run
        try:
            _, rs = recovery_run(declaration_ids, name)
            data["recovery"] = rs["totals"]
        except Exception as e:  # registrations unavailable (e.g. no Individual Assistance): brief without it
            print(f"Recovery gap skipped: {e}", file=sys.stderr)

    cols = ["fips", "county_name", "state_abbr", "declarations", "area_weight", "acs_owner_occupied", "acs_with_mortgage",
            "acs_with_mortgage_moe", "nfip_res_structures", "nfip_res_policies", "nfip_penetration_rate",
            "nfip_sfha_structures", "nfip_sfha_policies", "nfip_penetration_rate_sfha", "sfha_uninsured",
            "nonrenewal_rate_2018", "nonrenewal_rate_2023", "nri_risk_rating", "nri_eal_building_usd",
            "decl_last10y", "nfip_claims_last10y", "nfip_paid_last10y_usd", "event_claims", "event_paid"]
    data["counties"][cols].sort_values("acs_with_mortgage", ascending=False).to_csv(out / "counties.csv", index=False)

    summary = {"name": name, "dataset_version": DATASET_VERSION,
               "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "declarations": json.loads(d.to_json(orient="records", date_format="iso")),
               "incident_category": data["category"], "totals": data["totals"],
               "delinquency_uplift": None if not data["uplift"] else
               dict(zip(["low", "high", "source", "own_estimate"], data["uplift"]))}
    (out / "summary.json").write_text(json.dumps(summary, indent=2, default=str))

    draw_map(data["counties"], out / "map.png")
    write_pdf(data, name, out / "brief.pdf", out / "map.png")
    return out
