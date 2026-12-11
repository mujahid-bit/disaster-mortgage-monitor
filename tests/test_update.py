"""Unit tests for the daily refresh of existing recovery-gap briefs."""
import json

import pandas as pd
import pytest

from dmim import brief, recovery, update


@pytest.fixture
def site(tmp_path, monkeypatch):
    out = tmp_path / "storm"
    out.mkdir()
    path = out / "recovery_summary.json"
    path.write_text(json.dumps({"name": "Storm", "declarations": ["DR-1-FL"],
                                "totals": {"all_registrations": 100, "owners_stranded": 5}}))
    monkeypatch.setattr(update, "BRIEFS", tmp_path)

    def go(all_registrations=100, owners_stranded=5, age_days=10, error=None):
        calls = []

        def fake_run(ids, name):
            calls.append(ids)
            if error:
                raise error
            new = {"name": name, "declarations": ids, "generated_utc": "new",
                   "totals": {"all_registrations": all_registrations, "owners_stranded": owners_stranded}}
            path.write_text(json.dumps(new))
            return out, new

        monkeypatch.setattr(recovery, "run", fake_run)
        monkeypatch.setattr(brief, "make_brief", lambda *a: None)
        when = pd.Timestamp.now(tz="UTC").tz_localize(None).normalize() - pd.Timedelta(days=age_days)
        update.refresh_recovery(pd.DataFrame({"declaration_id": ["DR-1-FL"], "declaration_date": [when]}))
        return calls, path.read_text()
    go.original = path.read_text()
    return go


def test_changed_numbers_are_written(site):
    _, text = site(all_registrations=120, owners_stranded=7)
    assert json.loads(text)["totals"]["owners_stranded"] == 7


def test_unchanged_numbers_leave_files_alone(site):
    _, text = site()
    assert text == site.original


def test_old_disasters_not_refreshed(site):
    calls, text = site(owners_stranded=7, age_days=400)
    assert calls == [] and text == site.original


def test_failed_or_incomplete_download_keeps_last_version(site):
    assert site(error=RuntimeError("FEMA down"))[1] == site.original
    assert site(all_registrations=10)[1] == site.original
