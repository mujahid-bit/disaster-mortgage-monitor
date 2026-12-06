"""Checks on the built dataset. Run after `python -m dmim build`:  pytest -q"""
import json

import pandas as pd
import pytest

from dmim.config import PROCESSED

pytestmark = pytest.mark.skipif(not (PROCESSED / "county_profile.csv").exists(), reason="dataset not built")


@pytest.fixture(scope="module")
def prof():
    return pd.read_csv(PROCESSED / "county_profile.csv", dtype={"fips": str})


@pytest.fixture(scope="module")
def cy():
    return pd.read_csv(PROCESSED / "county_year.csv", dtype={"fips": str})


@pytest.fixture(scope="module")
def decl():
    return pd.read_csv(PROCESSED / "declaration_counties.csv", dtype={"fips": str})


def test_keys_unique(prof, cy, decl):
    assert prof["fips"].is_unique
    assert not cy.duplicated(["fips", "year"]).any()
    assert not decl.duplicated(["declaration_id", "fips"]).any()


def test_fips_format(prof):
    assert prof["fips"].str.fullmatch(r"\d{5}").all()


def test_coverage(prof):
    assert len(prof) > 3200
    assert prof["acs_with_mortgage"].notna().mean() > 0.99
    assert prof["nfip_penetration_rate"].notna().mean() > 0.85
    assert prof["nonrenewal_rate_2023"].notna().mean() > 0.95


def test_shares_in_range(prof):
    for c in ["acs_mortgage_share", "nfip_uninsured_share", "nfip_uninsured_share_sfha", "nri_eal_building_rate"]:
        s = prof[c].dropna()
        assert s.between(0, 1).all(), c


def test_acs_adds_up(prof):
    d = prof.dropna(subset=["acs_owner_occupied"])
    assert ((d["acs_with_mortgage"] + d["acs_without_mortgage"] - d["acs_owner_occupied"]).abs() <= 1).all()


def test_connecticut_regions(prof, cy):
    ct = prof[prof["fips"].str.startswith("09")]
    assert sorted(ct["fips"]) == [f"091{i}0" for i in range(1, 10)]
    # Declarations and claims from former CT counties must land on the regions.
    assert cy[cy["fips"].str.startswith("09") & (cy["year"] == 2011)]["decl_total"].min() > 0
    assert cy[cy["fips"].str.startswith("09")]["nfip_claims"].sum() > 20000


def test_known_events(cy, decl):
    # Hurricane Harvey: Harris County TX, 2017, tens of thousands of NFIP claims, billions paid.
    h = cy[(cy["fips"] == "48201") & (cy["year"] == 2017)].iloc[0]
    assert h["nfip_claims"] > 30000 and h["nfip_paid_usd"] > 3e9
    # Hurricane Ian (DR-4673-FL) covered Lee County.
    assert ((decl["declaration_id"] == "DR-4673-FL") & (decl["fips"] == "12071")).any()


def test_county_city_pairs_distinct(prof):
    p = prof.set_index("fips")
    assert p.loc["24005", "nonrenewal_rate_2023"] != p.loc["24510", "nonrenewal_rate_2023"]  # Baltimore county / city


def test_metadata_has_checksums():
    m = json.loads((PROCESSED / "build_metadata.json").read_text())
    for key, v in m["inputs"].items():
        assert len(v["sha256"]) == 64, key
