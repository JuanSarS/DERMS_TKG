"""Export only one persisted cloud run; full RDF stays in ignored local output."""

import argparse
import hashlib
import json
import sqlite3
from pathlib import Path
from uuid import UUID

import httpx

from backend.app.settings import ROOT


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--run-id", required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--store", type=Path, default=ROOT / "data/runtime/derms.sqlite")
    args = p.parse_args()
    rid = str(UUID(args.run_id))
    if args.output.exists():
        raise ValueError("Choose a new output directory to preserve evidence")
    args.output.mkdir(parents=True)
    with httpx.Client(
        base_url="http://127.0.0.1:8088", timeout=60, follow_redirects=False
    ) as client:
        for kind in ["json", "csv"]:
            response = client.get(
                f"/api/research/v1/portfolios/{rid}/export", params={"format": kind}
            )
            response.raise_for_status()
            (args.output / f"portfolio.{kind}").write_bytes(response.content)
    with sqlite3.connect(args.store.resolve().as_uri() + "?mode=ro", uri=True) as db:
        rows = db.execute(
            "SELECT s,p,o,g FROM rdf_quads WHERE g LIKE ? ORDER BY g,s,p,o",
            ("<urn:derms:research:" + rid + ":%>",),
        ).fetchall()
    with (args.output / "run_dataset.nq").open("w", encoding="utf8", newline="\n") as f:
        for s, pred, o, g in rows:
            f.write(f"{s} {pred} {o} {g} .\n")
    manifest = {
        "run_id": rid,
        "rdf_quads": len(rows),
        "graphs": len({r[3] for r in rows}),
        "privacy": "Full RDF is local/private; do not commit or publish blindly",
        "hashes": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in args.output.iterdir()
            if p.is_file()
        },
    }
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    main()
