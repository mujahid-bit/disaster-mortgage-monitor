"""Daily update: refresh declarations, rebuild the dataset, and brief every new major (DR)
declaration that does not have a brief yet. Keeps briefs/index.json as the list of briefs."""
import json
import sys
from datetime import datetime, timedelta, timezone

import pandas as pd

from .build import build
from .config import BRIEFS, PROCESSED, SOURCES
from .sources import fetch

INDEX = BRIEFS / "index.json"


def load_index():
    return json.loads(INDEX.read_text()) if INDEX.exists() else []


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
    done = {b["declaration_id"] for b in index}
    for r in new.itertuples():
        if r.declaration_id in done:
            continue
        name = f"{r.title.title()} ({r.declaration_id})"
        out = make_brief([r.declaration_id], name)
        summary = json.loads((out / "summary.json").read_text())
        index.append({"declaration_id": r.declaration_id, "name": name, "state": r.state,
                      "declared": str(r.declared.date()), "path": out.name,
                      "with_mortgage": summary["totals"]["with_mortgage"],
                      "counties": summary["totals"]["counties"]})
        print(f"Brief: {name}", file=sys.stderr)
    index.sort(key=lambda b: b["declared"], reverse=True)
    INDEX.write_text(json.dumps(index, indent=2))
    return index
