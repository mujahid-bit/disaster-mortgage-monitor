"""Unit tests for the Homeowner Recovery Gap logic, on synthetic registrations."""
import pandas as pd

from dmim.recovery import prepare, summarize


def reg(**kw):
    base = dict(id=0, disasterNumber=1, fips="12033", censusGeoid="120330028021", ownRent="O", primaryResidence=True,
                residenceType="H", homeOwnersInsurance=False, floodInsurance=False, floodDamage=False, destroyed=False,
                rpfvl=0.0, repairAmount=0.0, replacementAmount=0.0, unmetNeedRp=0.0, grossIncome="$30,001-$60,000",
                inspnReturned=True, habitabilityRepairsRequired=None, appliedDate="2026-10-29", lastRefresh=None)
    base.update(kw)
    return base


def frame(*rows):
    return pd.DataFrame([dict(r, id=i) for i, r in enumerate(rows)])


def test_renters_and_secondary_homes_excluded():
    o = prepare(frame(reg(ownRent="R", rpfvl=5000), reg(primaryResidence=False, rpfvl=5000), reg(rpfvl=5000)))
    assert len(o) == 1


def test_flood_damage_needs_flood_insurance():
    o = prepare(frame(
        reg(rpfvl=9000, floodDamage=True, homeOwnersInsurance=True, floodInsurance=False),  # HO policy excludes flood
        reg(rpfvl=9000, floodDamage=True, floodInsurance=True),
        reg(rpfvl=9000, floodDamage=False, homeOwnersInsurance=True),                       # wind, insured
    ))
    assert o["uninsured_damaged"].tolist() == [True, False, False]
    assert o["flood_no_flood_ins"].tolist() == [True, False, False]


def test_stranded_definition():
    o = prepare(frame(
        reg(rpfvl=15000, habitabilityRepairsRequired=True),                         # stranded
        reg(rpfvl=15000, habitabilityRepairsRequired=True, repairAmount=15000),     # FEMA paid -> not stranded
        reg(rpfvl=15000, habitabilityRepairsRequired=False),                        # livable -> not stranded
        reg(rpfvl=15000, habitabilityRepairsRequired=True, homeOwnersInsurance=True),  # insured -> not stranded
        reg(rpfvl=40000, destroyed=True, grossIncome="<$15,000"),                   # destroyed, low income -> stranded
    ))
    assert o["stranded"].tolist() == [True, False, False, False, True]
    s = summarize(o, "fips").iloc[0]
    assert s["owners_stranded"] == 2 and s["owners_stranded_low_income"] == 1
    assert s["owners_damaged"] == 5 and s["owners_uninsured_damaged"] == 4


def test_tract_from_block_group():
    o = prepare(frame(reg(censusGeoid="120330028021")))
    assert o["tract"].iat[0] == "12033002802"
