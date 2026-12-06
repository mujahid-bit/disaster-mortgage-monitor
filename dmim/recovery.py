"""Homeowner Recovery Gap: observed, uninsured, unrepaired damage to owner-occupied homes.

For a FEMA disaster, this module reads FEMA's household-level Individuals and Households Program
registrations (OpenFEMA "Valid Registrations v2", anonymized, refreshed daily) and measures, by
census tract and county:

  - owner-occupied primary homes with FEMA-verified real-property damage,
  - how many had no insurance that applies to that damage (flood damage without flood
    insurance counts as uninsured; standard homeowners policies exclude flood),
  - the repair cost FEMA verified, what FEMA paid, and the unfunded remainder for uninsured
    owners (FEMA's own "unmet need" field), and
  - an estimate of how many of those uninsured, damaged owners carry a mortgage (tract
    mortgage share from Census ACS B25081).

Uninsured owners with large unfunded repairs are the households most likely to fall behind on
their mortgages. This is visible from FEMA data within days, weeks before delinquencies appear
in servicer data.

    python -m dmim recovery DR-4955-FL
"""
import json
import sys
import time
from datetime import datetime, timezone

import numpy as np
import pandas as pd
import requests

from .config import BRIEFS, PROCESSED, RAW, SOURCES

API = "https://www.fema.gov/api/open/v2/IndividualsAndHouseholdsProgramValidRegistrations"
FIELDS = ["id", "disasterNumber", "fips", "censusGeoid", "ownRent", "primaryResidence", "residenceType",
          "homeOwnersInsurance", "floodInsurance", "floodDamage", "destroyed", "rpfvl", "repairAmount",
          "replacementAmount", "unmetNeedRp", "grossIncome", "inspnReturned", "habitabilityRepairsRequired",
          "appliedDate", "lastRefresh"]
PAGE = 10000
IHP_DIR = RAW / "ihp"

# Household income bands as coded by FEMA; "low income" = up to $30,000.
LOW_INCOME_BANDS = {"0", "<$15,000", "$15,000-$30,000"}


def log(msg):
    print(msg, file=sys.stderr)


# ---------------------------------------------------------------- fetch

def _get(params, tries=5):
    for i in range(tries):
        try:
            r = requests.get(API, params=params, timeout=180)
            r.raise_for_status()
            return r.json()
        except (requests.RequestException, ValueError) as e:
            if i == tries - 1:
                raise
            resp = getattr(e, "response", None)
            retry_after = resp.headers.get("Retry-After") if resp is not None else None
            wait = int(retry_after) if retry_after and retry_after.isdigit() else 15 * 2 ** i
            log(f"  retry in {wait}s ({e.__class__.__name__})")
            time.sleep(wait)


def fetch_registrations(disaster_number, max_age_hours=20):
    """Download every registration for one disaster (cached; refreshed if older than max_age_hours)."""
    IHP_DIR.mkdir(parents=True, exist_ok=True)
    path = IHP_DIR / f"{disaster_number}.parquet"
    meta_path = IHP_DIR / f"{disaster_number}.json"
    if path.exists() and meta_path.exists():
        age = (datetime.now(timezone.utc) - datetime.fromisoformat(json.loads(meta_path.read_text())["retrieved_utc"])).total_seconds()
        if age < max_age_hours * 3600:
            return pd.read_parquet(path)

    flt = f"disasterNumber eq {int(disaster_number)}"
    base = {"$select": ",".join(FIELDS), "$orderby": "id", "$top": PAGE}
    # Keyset paging (id > last id seen): constant cost per page, unlike deep $skip, and no
    # $count, which times out on large disasters. One request at a time: OpenFEMA rate-limits
    # concurrent clients (HTTP 429).
    rows, last_id, pages = [], None, 0
    while True:
        f = flt if last_id is None else f"{flt} and id gt {last_id}"
        part = _get({**base, "$filter": f})["IndividualsAndHouseholdsProgramValidRegistrations"]
        rows.extend(part)
        pages += 1
        if pages % 5 == 0:
            log(f"  DR {disaster_number}: {len(rows):,} registrations so far")
        if len(part) < PAGE:
            break
        last_id = part[-1]["id"]
        time.sleep(1)
    total = len(rows)
    log(f"DR {disaster_number}: {total:,} registrations")
    d = pd.DataFrame(rows, columns=FIELDS).drop_duplicates("id")
    if len(d) != total:
        raise RuntimeError(f"Duplicate ids in download: {total - len(d)}")
    d.to_parquet(path, index=False)
    meta_path.write_text(json.dumps({"disaster_number": int(disaster_number), "records": len(d), "pages": pages,
                                     "retrieved_utc": datetime.now(timezone.utc).isoformat(), "url": API,
                                     "filter": flt}, indent=2))
    return d


# ---------------------------------------------------------------- measure

def prepare(d):
    """Owner-occupied primary residences, with derived flags."""
    o = d[(d["ownRent"] == "O") & (d["primaryResidence"] == True)].copy()  # noqa: E712
    for c in ["rpfvl", "repairAmount", "replacementAmount", "unmetNeedRp"]:
        o[c] = pd.to_numeric(o[c], errors="coerce").fillna(0.0)
    for c in ["homeOwnersInsurance", "floodInsurance", "floodDamage", "destroyed"]:
        o[c] = o[c].astype("boolean").fillna(False).astype(bool)
    o["tract"] = o["censusGeoid"].astype(str).str[:11].where(o["censusGeoid"].notna())
    o["fips"] = o["fips"].astype(str).str.zfill(5)
    o["damaged"] = o["rpfvl"] > 0
    # Insurance that applies to the damage: flood damage needs flood insurance.
    o["covered"] = np.where(o["floodDamage"], o["floodInsurance"], o["homeOwnersInsurance"] | o["floodInsurance"])
    o["uninsured_damaged"] = o["damaged"] & ~o["covered"]
    o["flood_no_flood_ins"] = o["damaged"] & o["floodDamage"] & ~o["floodInsurance"]
    o["fema_paid"] = o["repairAmount"] + o["replacementAmount"]
    o["needs_repair"] = o["habitabilityRepairsRequired"].astype("boolean").fillna(False).astype(bool) | o["destroyed"]
    # "Stranded": home needs repairs to be livable (or was destroyed), no insurance that applies,
    # and no FEMA repair or replacement award so far.
    o["uninsured_needing_repair"] = o["uninsured_damaged"] & o["needs_repair"]
    o["stranded"] = o["uninsured_damaged"] & o["needs_repair"] & (o["fema_paid"] == 0)
    o["gap"] = np.where(o["uninsured_damaged"], o["unmetNeedRp"], 0.0)
    o["low_income"] = o["grossIncome"].isin(LOW_INCOME_BANDS)
    return o


def summarize(o, by):
    g = o.groupby(by)
    out = pd.DataFrame({
        "owner_registrations": g.size(),
        "owners_damaged": g["damaged"].sum(),
        "owners_destroyed": g["destroyed"].sum(),
        "verified_loss_usd": g["rpfvl"].sum(),
        "fema_repair_paid_usd": g["fema_paid"].sum(),
        "owners_uninsured_damaged": g["uninsured_damaged"].sum(),
        "owners_flood_damage_no_flood_ins": g["flood_no_flood_ins"].sum(),
        "owners_uninsured_needing_repair": g["uninsured_needing_repair"].sum(),
        "owners_stranded": g["stranded"].sum(),
        "owners_stranded_low_income": o[o["stranded"] & o["low_income"]].groupby(by).size(),
        "unfunded_gap_usd": g["gap"].sum(),
    }).fillna(0)
    out["uninsured_share_of_damaged"] = out["owners_uninsured_damaged"] / out["owners_damaged"].replace(0, np.nan)
    return out


def acs_mortgage_share(level):
    """Mortgage share of owner-occupied homes by tract (level='tract') or county."""
    prefix, n = {"tract": ("1400000US", 11), "county": ("0500000US", 5)}[level]
    a = pd.read_csv(RAW / SOURCES["acs_mortgage"]["file"], sep="|", usecols=["GEO_ID", "B25081_E001", "B25081_E002"],
                    dtype={"GEO_ID": str})
    a = a[a["GEO_ID"].str.startswith(prefix)]
    return pd.Series((a["B25081_E002"] / a["B25081_E001"].replace(0, np.nan)).values, index=a["GEO_ID"].str[-n:])


def recovery_gap(disaster_number):
    d = fetch_registrations(disaster_number)
    o = prepare(d)
    if o.empty:  # no Individual Assistance registrations (e.g. Public Assistance-only declaration)
        return None

    tr = summarize(o.dropna(subset=["tract"]), "tract")
    share_t = acs_mortgage_share("tract")
    share_c = acs_mortgage_share("county")
    tr["fips"] = tr.index.str[:5]
    tr["mortgage_share"] = tr.index.map(share_t)
    tr["mortgage_share"] = tr["mortgage_share"].fillna(tr["fips"].map(share_c))  # 2020 tract not in ACS -> county share
    tr["est_mortgaged_stranded"] = tr["owners_stranded"] * tr["mortgage_share"]
    tr["est_mortgaged_uninsured_damaged"] = tr["owners_uninsured_damaged"] * tr["mortgage_share"]

    co = summarize(o, "fips")
    est = tr.groupby("fips")[["est_mortgaged_stranded", "est_mortgaged_uninsured_damaged"]].sum()
    co = co.join(est)
    # Owners without a tract code: use the county share.
    no_tract = o[o["tract"].isna()]
    if len(no_tract):
        extra = summarize(no_tract, "fips")
        s = extra.index.map(share_c)
        co["est_mortgaged_stranded"] = co["est_mortgaged_stranded"].fillna(0).add(extra["owners_stranded"] * s, fill_value=0)
        co["est_mortgaged_uninsured_damaged"] = co["est_mortgaged_uninsured_damaged"].fillna(0).add(
            extra["owners_uninsured_damaged"] * s, fill_value=0)
    prof = pd.read_csv(PROCESSED / "county_profile.csv", dtype={"fips": str}, usecols=["fips", "county_name", "state_abbr", "acs_with_mortgage"])
    co = prof.merge(co, left_on="fips", right_index=True, how="right")

    tot = summarize(o.assign(all=1), "all").iloc[0].to_dict()
    tot.update({
        "est_mortgaged_stranded": float(co["est_mortgaged_stranded"].sum()),
        "est_mortgaged_uninsured_damaged": float(co["est_mortgaged_uninsured_damaged"].sum()),
        "all_registrations": int(len(d)),
        "renter_registrations": int((d["ownRent"] == "R").sum()),
        "owners_inspected": int(o["inspnReturned"].astype("boolean").fillna(False).astype(bool).sum()),
        # Since 2025-26 FEMA reports verified loss as a few standard amounts, not measured cost.
        "loss_values_standardized": bool(((o.loc[o["damaged"], "rpfvl"] % 100) == 0).mean() > 0.9) if o["damaged"].any() else None,
        "latest_application": str(pd.to_datetime(d["appliedDate"]).max().date()) if len(d) else None,
    })
    tot = {k: (float(v) if isinstance(v, (np.floating, np.integer)) else v) for k, v in tot.items()}
    return {"tracts": tr.reset_index().rename(columns={"index": "tract"}), "counties": co, "totals": tot}


def run(declaration_ids, name=None):
    """Compute the recovery gap for one or more declarations and write briefs/<slug>/recovery_*."""
    from .brief import slugify
    decl = pd.read_csv(PROCESSED / "declaration_counties.csv", usecols=["declaration_id", "disaster_number", "declaration_title", "state"])
    sel = decl[decl["declaration_id"].isin([x.upper() for x in declaration_ids])].drop_duplicates("declaration_id")
    if sel.empty:
        raise SystemExit("Unknown declaration id(s)")
    results = [(did, recovery_gap(int(n))) for did, n in zip(sel["declaration_id"], sel["disaster_number"])]
    parts = [p for _, p in results if p is not None]
    covered = [did for did, p in results if p is not None]
    if not parts:
        raise RuntimeError("no homeowner registrations for these declarations (no Individual Assistance)")
    tracts = pd.concat([p["tracts"] for p in parts], ignore_index=True)
    counties = pd.concat([p["counties"] for p in parts], ignore_index=True)
    keys = parts[0]["totals"].keys()
    totals = {k: sum(p["totals"][k] for p in parts) for k in keys if isinstance(parts[0]["totals"][k], (int, float))}
    totals["uninsured_share_of_damaged"] = totals["owners_uninsured_damaged"] / totals["owners_damaged"] if totals["owners_damaged"] else None
    totals["latest_application"] = max(p["totals"]["latest_application"] or "" for p in parts)
    totals["declarations_covered"] = covered
    totals["declarations_without_registrations"] = [did for did, p in results if p is None]
    totals["loss_values_standardized"] = any(p["totals"]["loss_values_standardized"] for p in parts)

    if not name:
        name = f"{sel['declaration_title'].iat[0].title()} ({', '.join(sel['declaration_id'])})"
    out = BRIEFS / slugify(name)
    out.mkdir(parents=True, exist_ok=True)
    tracts.sort_values("owners_stranded", ascending=False).to_csv(out / "recovery_tracts.csv", index=False)
    counties.sort_values("owners_stranded", ascending=False).to_csv(out / "recovery_counties.csv", index=False)
    summary = {"name": name, "declarations": sel["declaration_id"].tolist(), "totals": totals,
               "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "source": API}
    (out / "recovery_summary.json").write_text(json.dumps(summary, indent=2, default=float))
    return out, summary
