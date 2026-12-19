"""Unit tests for the link-preview picture of the live monitor."""
import json

from dmim import share, update


def add(root, folder, stranded, latest):
    (root / folder).mkdir()
    (root / folder / "recovery_summary.json").write_text(json.dumps(
        {"name": folder, "totals": {"owners_stranded": stranded, "latest_application": latest}}))


def test_picks_newest_single_state_disaster(tmp_path, monkeypatch):
    monkeypatch.setattr(share, "BRIEFS", tmp_path)
    assert share.pick() is None
    add(tmp_path, "old-dr-1-fl", 50, "2025-01-07")
    add(tmp_path, "new-dr-2-al", 5, "2026-12-19")
    add(tmp_path, "empty-dr-3-tx", 0, "2026-12-20")      # nothing to show yet
    add(tmp_path, "combined-2026", 9, "2026-12-21")       # several states together
    assert share.pick()[0].name == "new-dr-2-al"


def test_bands_match_live_map():
    assert [share.band_color(n) for n in (0, 9, 10, 99, 100, 250)] == [
        "#E6E9E4", "#D3E4EE", "#9AC0D8", "#5795BB", "#1A6C9C", "#0B3D5C"]


def test_drawing_problem_does_not_stop_update(monkeypatch, capsys):
    def broken():
        raise RuntimeError("no outlines")
    monkeypatch.setattr(share, "make_picture", broken)
    update.refresh_picture()
    assert "kept last version" in capsys.readouterr().err
