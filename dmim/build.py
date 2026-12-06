"""Build the open county dataset from the cached raw sources.

Outputs (data/processed/):
  county_profile.csv     one row per county: latest snapshot of risk, insurance and mortgage exposure
  county_year.csv        one row per county per year: declarations, NFIP claims, non-renewals
  declaration_counties.csv  one row per (declaration, county): the trigger table for briefs
  build_metadata.json    version, build time, inputs (with checksums) and row counts
"""
import json
import re
import sys
import zipfile
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from .config import DATASET_VERSION, INCIDENT_CATEGORIES, INCIDENT_GROUPS, PROCESSED, RAW, SOURCES
from .sources import load_manifest

FIRST_YEAR = 1980


def log(msg):
    print(msg, file=sys.stderr)


# ---------------------------------------------------------------- county spine (NRI)

NRI_HAZARDS = {
    "HRCN": "hurricane",
    "IFLD": "inland_flood",
    "CFLD": "coastal_flood",
    "WFIR": "wildfire",
    "TRND": "tornado",
    "SWND": "strong_wind",
    "HAIL": "hail",
    "ERQK": "earthquake",
    "WNTW": "winter_weather",
}


def load_nri():
    with zipfile.ZipFile(RAW / SOURCES["nri"]["file"]) as z:
        name = next(n for n in z.namelist() if n.endswith("NRI_Table_Counties.csv"))
        with z.open(name) as f:
            d = pd.read_csv(f, dtype={"STCOFIPS": str, "STATEFIPS": str, "COUNTYFIPS": str}, low_memory=False)
    out = pd.DataFrame({
        "fips": d["STCOFIPS"].str.zfill(5),
        "state_abbr": d["STATEABBRV"],
        "state_name": d["STATE"],
        "county_name": d["COUNTY"],
        "county_type": d["COUNTYTYPE"],
        "population": d["POPULATION"],
        "nri_building_value_usd": d["BUILDVALUE"],
        "nri_risk_score": d["RISK_SCORE"],
        "nri_risk_rating": d["RISK_RATNG"],
        "nri_eal_total_usd": d["EAL_VALT"],
        "nri_eal_building_usd": d["EAL_VALB"],
        "nri_sovi_score": d["SOVI_SCORE"],
        "nri_resilience_score": d["RESL_SCORE"],
    })
    out["nri_eal_building_rate"] = out["nri_eal_building_usd"] / out["nri_building_value_usd"].replace(0, np.nan)
    for code, label in NRI_HAZARDS.items():
        out[f"nri_eal_building_{label}_usd"] = d[f"{code}_EALB"]
    return out


# ---------------------------------------------------------------- Connecticut

# Retired county FIPS codes still used in older FEMA records -> current codes.
# Splits are weighted equally (small, sparsely populated Alaska areas).
LEGACY_FIPS = {
    "46113": ["46102"],           # Shannon County SD -> Oglala Lakota County (2015)
    "51515": ["51019"],           # Bedford city VA -> Bedford County (2013)
    "02270": ["02158"],           # Wade Hampton AK -> Kusilvak (2015)
    "02261": ["02063", "02066"],  # Valdez-Cordova AK -> Chugach, Copper River (2019)
    "02280": ["02195", "02275"],  # Wrangell-Petersburg AK -> Petersburg, Wrangell (2008/2013)
    "02201": ["02198"],           # Prince of Wales-Outer Ketchikan AK -> Prince of Wales-Hyder (2008)
}


def load_geo_weights():
    """Weights mapping legacy county codes to the current county spine.

    Connecticut: the 8 legacy counties (still used by FEMA declarations, NFIP claims and the
    Senate non-renewal data) map to the 9 planning regions (used by NRI, ACS and NFIP penetration
    since 2022). weight = share of the legacy county's owner-occupied homes (ACS B25081, by town)
    in each region; `homes` = owner-occupied homes in the overlap.
    Other retired codes (LEGACY_FIPS) map with equal weights.
    Rows: old_fips, new_fips, weight (sums to 1 per old_fips), homes.
    """
    x = pd.read_excel(RAW / SOURCES["ct_crosswalk"]["file"])
    x.columns = [str(c).split("\n")[0] for c in x.columns]
    x = x.dropna(subset=["OLD_COUNTYFP", "NEW_COUNTYFP", "NEW_COUSUB_GEOID"])
    x["old_fips"] = "09" + x["OLD_COUNTYFP"].astype(int).astype(str).str.zfill(3)
    x["new_fips"] = "09" + x["NEW_COUNTYFP"].astype(int).astype(str).str.zfill(3)
    x["town_geoid"] = x["NEW_COUSUB_GEOID"].astype("int64").astype(str).str.zfill(10)

    acs = pd.read_csv(RAW / SOURCES["acs_mortgage"]["file"], sep="|", usecols=["GEO_ID", "B25081_E001"], dtype={"GEO_ID": str})
    towns = acs[acs["GEO_ID"].str.startswith("0600000US09")]
    towns = pd.Series(towns["B25081_E001"].values, index=towns["GEO_ID"].str[-10:])
    x["homes"] = x["town_geoid"].map(towns).fillna(0)

    w = x.groupby(["old_fips", "new_fips"])["homes"].sum().reset_index()
    w["weight"] = w["homes"] / w.groupby("old_fips")["homes"].transform("sum")
    legacy = pd.DataFrame([(o, n, 1 / len(ns), np.nan) for o, ns in LEGACY_FIPS.items() for n in ns],
                          columns=["old_fips", "new_fips", "weight", "homes"])
    return pd.concat([w[["old_fips", "new_fips", "weight", "homes"]], legacy], ignore_index=True)


def remap_legacy(df, weights, value_cols=()):
    """Replace legacy county codes with current ones. Value columns are split by weight;
    each row is copied to every overlapping current county with an `area_weight` column."""
    is_old = df["fips"].isin(weights["old_fips"])
    if not is_old.any():
        return df.assign(area_weight=1.0)
    old = df[is_old].merge(weights, left_on="fips", right_on="old_fips")
    old["fips"] = old["new_fips"]
    old["area_weight"] = old["weight"]
    for c in value_cols:
        old[c] = old[c] * old["weight"]
    old = old.drop(columns=["old_fips", "new_fips", "weight", "homes"])
    return pd.concat([df[~is_old].assign(area_weight=1.0), old], ignore_index=True)


# ---------------------------------------------------------------- declarations

def load_declarations(spine, geo_weights):
    d = pd.read_parquet(RAW / SOURCES["declarations"]["file"])
    d["fips"] = d["fipsStateCode"].astype(str).str.zfill(2) + d["fipsCountyCode"].astype(str).str.zfill(3)
    d["statewide"] = d["fipsCountyCode"].astype(str).str.zfill(3) == "000"
    # Legacy codes (CT counties, retired FIPS) -> current counties. A CT planning region counts as
    # declared if it overlaps a declared legacy county.
    # area_weight here = share of the current county's homes that lie inside declared legacy
    # counties (summed over all declared legacy counties; 1.0 for ordinary counties).
    w = geo_weights.copy()
    w["weight"] = (w["homes"] / w.groupby("new_fips")["homes"].transform("sum")).fillna(1.0)
    d = remap_legacy(d, w)
    share = d.groupby(["femaDeclarationString", "fips"])["area_weight"].transform("sum").clip(upper=1.0)
    d = d.assign(area_weight=share).drop_duplicates(["femaDeclarationString", "fips"])

    # Statewide designations apply to every county in the state.
    sw = d[d["statewide"]]
    counties_by_state = spine.assign(st=spine["fips"].str[:2]).groupby("st")["fips"].apply(list)
    sw = sw.assign(fips=sw["fipsStateCode"].astype(str).str.zfill(2).map(counties_by_state)).explode("fips")
    d = pd.concat([d[~d["statewide"]], sw.dropna(subset=["fips"])], ignore_index=True)

    d["incident_category"] = d["incidentType"].map(INCIDENT_GROUPS).fillna("other")
    d["incident_begin"] = pd.to_datetime(d["incidentBeginDate"], utc=True).dt.tz_localize(None)
    d["declaration_date"] = pd.to_datetime(d["declarationDate"], utc=True).dt.tz_localize(None)
    d["incident_end"] = pd.to_datetime(d["incidentEndDate"], utc=True, errors="coerce").dt.tz_localize(None)

    out = (d.sort_values("declaration_date")
             .drop_duplicates(["femaDeclarationString", "fips"])
             [["femaDeclarationString", "disasterNumber", "declarationType", "state", "fips", "designatedArea",
               "statewide", "area_weight", "incidentType", "incident_category", "declarationTitle", "incident_begin",
               "incident_end", "declaration_date", "iaProgramDeclared", "ihProgramDeclared", "paProgramDeclared"]]
             .rename(columns={"femaDeclarationString": "declaration_id", "disasterNumber": "disaster_number",
                              "declarationType": "declaration_type", "designatedArea": "designated_area",
                              "incidentType": "incident_type", "declarationTitle": "declaration_title",
                              "iaProgramDeclared": "ia_program", "ihProgramDeclared": "ih_program",
                              "paProgramDeclared": "pa_program"}))
    out["in_spine"] = out["fips"].isin(spine["fips"])
    return out.reset_index(drop=True)


def declarations_by_year(decl):
    d = decl[decl["in_spine"]].copy()
    d["year"] = d["incident_begin"].dt.year
    d = d[d["year"] >= FIRST_YEAR]
    # One count per disaster number per county (a DR and an EM for the same event count once each type).
    g = d.groupby(["fips", "year"])
    out = pd.DataFrame({
        "decl_total": g["disaster_number"].nunique(),
        "decl_major": d[d["declaration_type"] == "DR"].groupby(["fips", "year"])["disaster_number"].nunique(),
    })
    cats = (d.groupby(["fips", "year", "incident_category"])["disaster_number"].nunique()
              .unstack(fill_value=0).reindex(columns=INCIDENT_CATEGORIES, fill_value=0)
              .add_prefix("decl_"))
    return out.join(cats, how="outer").fillna(0).astype(int)


# ---------------------------------------------------------------- NFIP claims

def load_claims(geo_weights):
    cols = ["countyCode", "yearOfLoss", "dateOfLoss", "netBuildingPaymentAmount", "netContentsPaymentAmount",
            "netIccPaymentAmount", "buildingDamageAmount", "primaryResidenceIndicator", "occupancyType"]
    d = pd.read_parquet(RAW / SOURCES["nfip_claims"]["file"], columns=cols)
    d = d.dropna(subset=["countyCode"])
    d["fips"] = d["countyCode"].astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(5)
    pay = ["netBuildingPaymentAmount", "netContentsPaymentAmount", "netIccPaymentAmount"]
    for c in pay + ["buildingDamageAmount"]:
        d[c] = pd.to_numeric(d[c], errors="coerce").astype("float64")  # parquet stores decimals
    d["paid"] = d[pay].fillna(0).sum(axis=1)
    d["dateOfLoss"] = pd.to_datetime(d["dateOfLoss"], utc=True, errors="coerce").dt.tz_localize(None)
    # occupancyType 1, 11, 14 = single-family / residential 1-4 family in v3 coding.
    d["residential"] = d["occupancyType"].isin([1, 2, 3, 11, 12, 13, 14, 15, 16])
    # Legacy codes (CT, retired FIPS): split claims across planning regions by share of homes (fractional counts).
    d["n"] = 1.0
    d["n_res"] = d["residential"].astype(float)
    d = remap_legacy(d, geo_weights, value_cols=["paid", "buildingDamageAmount", "n", "n_res"])
    return d[["fips", "yearOfLoss", "dateOfLoss", "paid", "n", "n_res"]]



def claims_by_year(claims):
    d = claims[claims["yearOfLoss"] >= FIRST_YEAR]
    g = d.groupby(["fips", d["yearOfLoss"].astype(int).rename("year")])
    return pd.DataFrame({
        "nfip_claims": g["n"].sum().round(0),
        "nfip_claims_residential": g["n_res"].sum().round(0),
        "nfip_paid_usd": g["paid"].sum().round(0),
    })


# ---------------------------------------------------------------- non-renewals (name matching)

_SUFFIXES = r"\b(COUNTY|PARISH|BOROUGH|CITY AND BOROUGH|CENSUS AREA|MUNICIPALITY|MUNICIPIO|PLANNING REGION)\b"


def _norm(name):
    s = str(name).upper().replace(".", "").replace("'", "").replace("-", " ")
    s = re.sub(r"\bSAINT\b", "ST", s)
    s = re.sub(r"\bSAINTE\b", "STE", s)
    s = re.sub(_SUFFIXES, "", s)
    return re.sub(r"\s+", "", s)


# Spelling differences between the Senate data and Census names.
NAME_ALIASES = {
    ("CA", "ANGELES"): "LOS ANGELES",
    ("CA", "SAN BERNANDINO"): "SAN BERNARDINO",
    ("GA", "MACON-BIBB"): "BIBB",
    ("TX", "ARKANSAS"): "ARANSAS",
}


def load_nonrenewals(spine, geo_weights):
    d = pd.read_csv(RAW / SOURCES["nonrenewals"]["file"])
    d.columns = ["county_raw", "nonrenewals", "policies_end_year", "policies_in_force", "rate_pct", "year", "state_abbr"]
    d["nonrenewal_rate"] = pd.to_numeric(d["rate_pct"].astype(str).str.rstrip("%"), errors="coerce") / 100

    # Build lookup keys for each spine county: bare name and name + type (for independent cities).
    sp = spine[["fips", "state_abbr", "county_name", "county_type"]].copy()
    keys = pd.concat([
        sp.assign(key=sp["county_name"].map(_norm)),
        sp.assign(key=(sp["county_name"] + " " + sp["county_type"].fillna("")).map(_norm)),
    ])
    # A bare name shared by a county and an independent city (Baltimore, St. Louis, Fairfax)
    # means the county; the city is matched by "<name> CITY".
    keys["is_city"] = keys["county_type"].fillna("").str.lower().eq("city")
    keys = keys.sort_values("is_city").drop_duplicates(["state_abbr", "key"])
    lookup = keys.set_index(["state_abbr", "key"])["fips"].to_dict()
    # Connecticut rows use the 8 legacy counties.
    x = pd.read_excel(RAW / SOURCES["ct_crosswalk"]["file"])
    x.columns = [str(c).split("\n")[0] for c in x.columns]
    for name, fp in x.dropna(subset=["OLD_COUNTYFP"]).groupby("OLD_COUNTY_NAMELSAD")["OLD_COUNTYFP"].first().items():
        lookup[("CT", _norm(name))] = "09" + str(int(fp)).zfill(3)

    rows, unmatched = [], set()
    for r in d.itertuples(index=False):
        if r.state_abbr == "Unknown":
            continue
        raw = NAME_ALIASES.get((r.state_abbr, str(r.county_raw).strip()), r.county_raw)
        parts = [p.strip() for p in str(raw).split("/") if p.strip()]
        grouped = len(parts) > 1
        for p in parts:
            fips = lookup.get((r.state_abbr, _norm(p)))
            if fips is None:
                unmatched.add((r.state_abbr, p))
                continue
            rows.append((fips, int(r.year), r.nonrenewal_rate, r.nonrenewals, r.policies_in_force, grouped))
    out = pd.DataFrame(rows, columns=["fips", "year", "nonrenewal_rate", "nonrenewals", "policies_in_force",
                                      "nonrenewal_grouped"])
    # Grouped rows report group totals; keep counts only for single-county rows.
    out.loc[out["nonrenewal_grouped"], ["nonrenewals", "policies_in_force"]] = np.nan
    out = out.drop_duplicates(["fips", "year"])

    # CT legacy counties -> planning regions: home-weighted average rate of overlapping counties.
    ct = out[out["fips"].isin(geo_weights["old_fips"]) & out["fips"].str.startswith("09")]
    if len(ct):
        ct = ct.merge(geo_weights, left_on="fips", right_on="old_fips")
        ct["wr"] = ct["nonrenewal_rate"] * ct["homes"]
        g = ct.groupby(["new_fips", "year"])
        ctr = (g["wr"].sum() / g["homes"].sum()).rename("nonrenewal_rate").reset_index()
        ctr = ctr.rename(columns={"new_fips": "fips"}).assign(nonrenewals=np.nan, policies_in_force=np.nan,
                                                              nonrenewal_grouped=True)
        out = pd.concat([out[~out["fips"].isin(ct["old_fips"])], ctr], ignore_index=True)
    return out.set_index(["fips", "year"]), sorted(unmatched)


# ---------------------------------------------------------------- NFIP penetration, ACS

def load_penetration():
    d = pd.read_csv(RAW / SOURCES["nfip_penetration"]["file"], dtype={"fipsCode": str})
    return pd.DataFrame({
        "fips": d["fipsCode"].str.zfill(5),
        "nfip_res_structures": d["totalResStructures"],
        "nfip_res_policies": d["resContractsInForce"],
        "nfip_penetration_rate": d["resPenetrationRate"],
        "nfip_sfha_structures": d["totalResStructuresSfha"],
        "nfip_sfha_policies": d["resContractsInForceSfha"],
        "nfip_penetration_rate_sfha": d["resPenetrationRateSfha"],
        "nfip_penetration_as_of": pd.to_datetime(d["asOfDate"]).dt.date.astype(str),
    }).drop_duplicates("fips")


def load_acs():
    d = pd.read_csv(RAW / SOURCES["acs_mortgage"]["file"], sep="|", dtype={"GEO_ID": str})
    d = d[d["GEO_ID"].str.startswith("0500000US")]
    out = pd.DataFrame({
        "fips": d["GEO_ID"].str[-5:],
        "acs_owner_occupied": d["B25081_E001"],
        "acs_with_mortgage": d["B25081_E002"],
        "acs_with_mortgage_moe": d["B25081_M002"],
        "acs_without_mortgage": d["B25081_E009"],
    })
    bad = (out["acs_with_mortgage"] + out["acs_without_mortgage"] - out["acs_owner_occupied"]).abs() > 1
    if bad.any():
        raise ValueError(f"ACS B25081 columns do not add up for {bad.sum()} counties; check table layout")
    out["acs_mortgage_share"] = out["acs_with_mortgage"] / out["acs_owner_occupied"].replace(0, np.nan)
    return out


# ---------------------------------------------------------------- assemble

def build():
    PROCESSED.mkdir(parents=True, exist_ok=True)
    log("Loading NRI county spine")
    spine = load_nri()
    geo_weights = load_geo_weights()
    log("Loading declarations")
    decl = load_declarations(spine, geo_weights)
    log("Loading NFIP claims (large)")
    claims = load_claims(geo_weights)
    log("Loading non-renewals")
    nonren, unmatched = load_nonrenewals(spine, geo_weights)
    pen = load_penetration()
    acs = load_acs()

    this_year = datetime.now(timezone.utc).year
    idx = pd.MultiIndex.from_product([spine["fips"], range(FIRST_YEAR, this_year + 1)], names=["fips", "year"])
    cy = pd.DataFrame(index=idx)
    cy = cy.join(declarations_by_year(decl)).join(claims_by_year(claims)).join(nonren)
    count_cols = [c for c in cy.columns if c.startswith("decl_")] + ["nfip_claims", "nfip_claims_residential", "nfip_paid_usd"]
    cy[count_cols] = cy[count_cols].fillna(0).astype("int64")
    cy["nonrenewal_grouped"] = cy["nonrenewal_grouped"].astype("boolean")
    # Rates on fewer than 500 policies are unstable (e.g. 1 of 8 policies = 12.5%).
    cy["nonrenewal_small_base"] = (cy["policies_in_force"] < 500).astype("boolean").where(cy["policies_in_force"].notna())
    cy = cy.reset_index().merge(spine[["fips", "state_abbr", "county_name"]], on="fips")
    cy = cy[["fips", "state_abbr", "county_name", "year"] + [c for c in cy.columns if c not in ("fips", "state_abbr", "county_name", "year")]]

    # Profile: latest snapshot plus recent-history summaries.
    recent = cy[cy["year"].between(this_year - 10, this_year - 1)].groupby("fips")
    hist = pd.DataFrame({
        "decl_last10y": recent["decl_total"].sum(),
        "decl_major_last10y": recent["decl_major"].sum(),
        "nfip_claims_last10y": recent["nfip_claims"].sum(),
        "nfip_paid_last10y_usd": recent["nfip_paid_usd"].sum(),
    })
    nr = cy[cy["year"].isin([2018, 2023])].pivot(index="fips", columns="year", values="nonrenewal_rate")
    nr = nr.reindex(columns=[2018, 2023])
    nr.columns = ["nonrenewal_rate_2018", "nonrenewal_rate_2023"]

    prof = (spine.merge(acs, on="fips", how="left").merge(pen, on="fips", how="left")
                 .merge(hist, left_on="fips", right_index=True, how="left")
                 .merge(nr, left_on="fips", right_index=True, how="left"))
    # Policies can exceed FEMA's structure count (e.g. Orleans Parish SFHA); clip shares to [0, 1].
    prof["nfip_uninsured_share"] = (1 - prof["nfip_penetration_rate"]).clip(0, 1)
    prof["nfip_uninsured_share_sfha"] = (1 - prof["nfip_penetration_rate_sfha"]).clip(0, 1)
    prof["nfip_penetration_capped"] = (prof["nfip_penetration_rate"] > 1) | (prof["nfip_penetration_rate_sfha"] > 1)
    prof.insert(0, "dataset_version", DATASET_VERSION)

    decl_out = decl.copy()
    for c in ("incident_begin", "incident_end", "declaration_date"):
        decl_out[c] = decl_out[c].dt.date.astype(str).replace("NaT", "")

    prof.to_csv(PROCESSED / "county_profile.csv", index=False)
    cy.to_csv(PROCESSED / "county_year.csv", index=False)
    decl_out.to_csv(PROCESSED / "declaration_counties.csv", index=False)
    # Claim-level extract needed by the brief generator (county, date, paid); not part of the release.
    claims[claims["dateOfLoss"] >= "2000-01-01"][["fips", "dateOfLoss", "paid", "n", "n_res"]].to_parquet(
        PROCESSED / "_claims_since_2000.parquet", index=False)

    meta = {
        "dataset": "Disaster Mortgage Impact Monitor - open county dataset",
        "version": DATASET_VERSION,
        "built_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "inputs": load_manifest(),
        "rows": {"county_profile": len(prof), "county_year": len(cy), "declaration_counties": len(decl_out)},
        "coverage": {
            "counties": int(len(spine)),
            "with_acs": int(prof["acs_owner_occupied"].notna().sum()),
            "with_nfip_penetration": int(prof["nfip_penetration_rate"].notna().sum()),
            "with_nonrenewal_2023": int(prof["nonrenewal_rate_2023"].notna().sum()),
            "declaration_rows_outside_spine": int((~decl["in_spine"]).sum()),
            "nonrenewal_names_unmatched": len(unmatched),
        },
        "license": {"code": "MIT", "data": "CC BY 4.0"},
    }
    (PROCESSED / "build_metadata.json").write_text(json.dumps(meta, indent=2))
    unmatched_file = PROCESSED / "_nonrenewal_unmatched.txt"
    unmatched_file.unlink(missing_ok=True)
    if unmatched:
        unmatched_file.write_text("\n".join(f"{s}\t{n}" for s, n in unmatched))
    log(json.dumps(meta["rows"]) + "\n" + json.dumps(meta["coverage"], indent=2))
    return meta


if __name__ == "__main__":
    build()
