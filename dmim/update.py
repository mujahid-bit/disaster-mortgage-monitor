"""Daily update: refresh declarations, rebuild the dataset, and brief every new major (DR)
declaration that does not have a brief yet. Refreshes the homeowner recovery gap of recent
disasters, redraws the link-preview picture, and keeps briefs/index.json as the list of briefs."""
import json
import sys
from datetime import datetime, timedelta, timezone

import pandas as pd

from .build import build
from .config import BRIEFS, PROCESSED, SOURCES
from .sources import fetch

INDEX = BRIEFS / "index.json"
REFRESH_DAYS = 180  # keep updating a disaster's recovery gap for this long after its declaration


def load_index():
    return json.loads(INDEX.read_text()) if INDEX.exists() else []


def refresh_recovery(d, skip=()):
    """Re-measure the recovery gap of existing briefs for recent disasters.

    Files are rewritten only when FEMA's numbers changed. If FEMA cannot be reached, the last
    good brief is kept as it is.
    """
    from .brief import make_brief
    from .recovery import run
    cutoff = pd.Timestamp(datetime.now(timezone.utc).date() - timedelta(days=REFRESH_DAYS))
    declared = d.groupby("declaration_id")["declaration_date"].min()
    for path in sorted(BRIEFS.glob("*/recovery_summary.json")):
        if path.parent.name in skip:  # briefed moments ago in this run
            continue
        files = [path, path.with_name("recovery_tracts.csv"), path.with_name("recovery_counties.csv")]
        before = {f: f.read_bytes() for f in files if f.exists()}
        old = json.loads(before[path])
        ids, name = old["declarations"], old["name"]
        if not any(i in declared.index and declared[i] >= cutoff for i in ids):
            continue
        has_pdf = path.with_name("brief.pdf").exists()
        try:
            _, new = run(ids, name)
            if new["totals"]["all_registrations"] < 0.9 * old["totals"]["all_registrations"]:
                raise RuntimeError("far fewer registrations than last time; FEMA download looks incomplete")
            if json.loads(json.dumps(new["totals"], default=float)) == old["totals"]:
                for f, content in before.items():
                    f.write_bytes(content)
                continue
            if has_pdf:
                make_brief(ids, name)
        except Exception as e:
            for f, content in before.items():
                f.write_bytes(content)
            print(f"Refresh skipped, kept last version: {name}: {e}", file=sys.stderr)
            continue
        print(f"Refreshed: {name}", file=sys.stderr)


def refresh_picture():
    """Redraw the link-preview picture. A drawing problem never stops the daily update."""
    from .share import make_picture
    try:
        make_picture()
    except Exception as e:
        print(f"Preview picture skipped, kept last version: {e}", file=sys.stderr)


def update(days=30, refresh_all=False):
    for key in SOURCES:
        if refresh_all or key == "declarations":
            fetch(key, force=True)
        else:
            fetch(key)  # cached unless missing
    build()

    from .brief import make_brief
    d = pd.read_csv(PROCESSED / "declaration_counties.csv", parse_dates=["declaration_date"])
    cutoff = pd.Timestamp(datetime.now(timezone.utc).date() - timedelta(days=days))
    new = (d[(d["declaration_type"] == "DR") & (d["declaration_date"] >= cutoff) & d["in_spine"]]
           .groupby("declaration_id").agg(title=("declaration_title", "first"), state=("state", "first"),
                                          declared=("declaration_date", "min"))
           .reset_index().sort_values("declared"))
    index = load_index()
    created = set()
    done = {b["declaration_id"] for b in index}
    for r in new.itertuples():
        if r.declaration_id in done:
            continue
        name = f"{r.title.title()} ({r.declaration_id})"
        out = make_brief([r.declaration_id], name)
        created.add(out.name)
        summary = json.loads((out / "summary.json").read_text())
        index.append({"declaration_id": r.declaration_id, "name": name, "state": r.state,
                      "declared": str(r.declared.date()), "path": out.name,
                      "with_mortgage": summary["totals"]["with_mortgage"],
                      "counties": summary["totals"]["counties"]})
        print(f"Brief: {name}", file=sys.stderr)
    index.sort(key=lambda b: b["declared"], reverse=True)
    INDEX.write_text(json.dumps(index, indent=2))
    refresh_recovery(d, skip=created)
    refresh_picture()
    return index
