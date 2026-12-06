"""Command line: python -m dmim {fetch,build,brief,latest}"""
import argparse
import sys
import warnings

warnings.filterwarnings("ignore", message=".*OpenSSL.*")


def main(argv=None):
    p = argparse.ArgumentParser(prog="dmim", description="Disaster Mortgage Impact Monitor")
    sub = p.add_subparsers(dest="cmd", required=True)

    f = sub.add_parser("fetch", help="download raw public sources into data/raw/")
    f.add_argument("--force", action="store_true", help="re-download even if cached")
    f.add_argument("--only", nargs="*", help="source keys to fetch (default: all)")

    sub.add_parser("build", help="build the county dataset into data/processed/")

    b = sub.add_parser("brief", help="generate a brief for one or more declarations")
    b.add_argument("declarations", nargs="+", help="FEMA declaration ids, e.g. DR-4955-FL")
    b.add_argument("--name", help="title for the brief, e.g. 'Hurricane Isaias (2026)'")
    b.add_argument("--no-recovery", action="store_true", help="skip the FEMA registrations recovery-gap section")

    r = sub.add_parser("recovery", help="homeowner recovery gap from FEMA household registrations")
    r.add_argument("declarations", nargs="+")
    r.add_argument("--name")

    u = sub.add_parser("update", help="daily job: refresh declarations, rebuild, brief new major declarations")
    u.add_argument("--days", type=int, default=30, help="brief major declarations from the last N days")
    u.add_argument("--refresh-all", action="store_true", help="also re-download every other source")

    lt = sub.add_parser("latest", help="list the most recent major disaster declarations")
    lt.add_argument("-n", type=int, default=15)

    a = p.parse_args(argv)
    if a.cmd == "fetch":
        from .sources import fetch_all
        fetch_all(force=a.force, only=a.only)
    elif a.cmd == "build":
        from .build import build
        build()
    elif a.cmd == "brief":
        from .brief import make_brief
        out = make_brief(a.declarations, a.name, recovery=not a.no_recovery)
        print(f"Brief written to {out}")
    elif a.cmd == "recovery":
        import json
        from .recovery import run
        out, summary = run(a.declarations, a.name)
        print(json.dumps(summary["totals"], indent=2, default=float))
        print(f"Written to {out}")
    elif a.cmd == "update":
        from .update import update
        update(days=a.days, refresh_all=a.refresh_all)
    elif a.cmd == "latest":
        import pandas as pd
        from .config import PROCESSED
        d = pd.read_csv(PROCESSED / "declaration_counties.csv")
        d = d[d["declaration_type"] == "DR"]
        g = (d.groupby(["declaration_id", "declaration_title", "incident_type", "declaration_date"])
               .size().rename("counties").reset_index().sort_values("declaration_date", ascending=False).head(a.n))
        print(g.to_string(index=False))


if __name__ == "__main__":
    sys.exit(main())
