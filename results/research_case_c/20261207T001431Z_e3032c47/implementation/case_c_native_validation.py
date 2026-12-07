"""Independent analytical OpenDSS check and source extraction, all local."""

import argparse
import hashlib
import json
import sys
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile


def validate(engine_repo):
    sys.path.insert(0, str(engine_repo))
    from altdss import altdss
    from packages.contracts.reliability import AssetReliabilityInput, ReliabilityInputs
    from packages.simulation_core.engine import OpenDSSContextEngine
    from packages.simulation_core.reliability import evaluate_reliability

    ctx = altdss.NewContext()
    ctx(f'Redirect "{(engine_repo / "tests/fixtures/reliability/master.dss").as_posix()}"')
    inputs = ReliabilityInputs(
        meter="meter",
        source="ANALYTICAL_SYNTHETIC_REAL_ENGINE",
        expected_customers=10,
        assets=[
            AssetReliabilityInput(
                element="Line.head", fault_rate=0.1, repair_hours=2, permanent_percent=100
            ),
            AssetReliabilityInput(
                element="Line.tail", fault_rate=0.2, repair_hours=3, permanent_percent=100
            ),
        ],
    )
    r = evaluate_reliability(ctx, inputs)
    expected_f, expected_d = 0.1 + 0.2, 0.1 * 2 + 0.2 * 3
    analytical_ok = (
        r.status == "ZONE_ONLY"
        and abs(r.zone.saifi_interruptions_per_customer_year - expected_f) < 1e-10
        and abs(r.zone.saidi_hours_per_customer_year - expected_d) < 1e-10
    )
    native = OpenDSSContextEngine(engine_repo / "data/research/ieee13/Master.dss")
    try:
        fixed = evaluate_reliability(native._ctx)
        native.set_storage_power("Storage.central", "671", 100)
        discharged = evaluate_reliability(native._ctx)
        invariance = fixed.zone == discharged.zone
    finally:
        native.close()
    return {
        "status": "PASS" if analytical_ok and invariance else "FAIL",
        "analytical": r.model_dump(mode="json"),
        "expected_SAIFI": expected_f,
        "expected_SAIDI": expected_d,
        "fixed_rate_bess_invariance": invariance,
        "fixed": fixed.model_dump(mode="json"),
        "after_discharge": discharged.model_dump(mode="json"),
        "engine_version": ctx.Version(),
        "python": sys.executable,
    }


def manuscript(path):
    ns = {
        "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
        "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
    }
    with ZipFile(path) as z:
        root = ET.fromstring(z.read("word/document.xml"))
    text = ["".join(p.itertext()) for p in root.findall(".//w:p", ns)]
    equations = [ET.tostring(e, encoding="unicode") for e in root.findall(".//m:oMath", ns)]
    return {
        "path": str(path),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "inspection": "LOCAL_OOXML_TEXT_AND_EQUATIONS; no page numbers visually verified in this run",
        "paragraphs": text,
        "equations_omml": equations,
        "tables": [
            [["".join(c.itertext()) for c in r.findall("w:tc", ns)] for r in t.findall("w:tr", ns)]
            for t in root.findall(".//w:tbl", ns)
        ],
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--engine-repo", required=True, type=Path)
    p.add_argument("--output", required=True, type=Path)
    p.add_argument("--manuscript", type=Path)
    args = p.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    result = validate(args.engine_repo)
    (args.output / "analytical_native_validation.json").write_text(
        json.dumps(result, indent=2), encoding="utf8"
    )
    if args.manuscript:
        # Private source content stays in the ignored local evidence directory.
        (args.output / "manuscript_extraction.json").write_text(
            json.dumps(manuscript(args.manuscript), indent=2), encoding="utf8"
        )
    print(
        "ANALYTICAL_NATIVE",
        result["status"],
        "BESS_FIXED_RATE_INVARIANCE",
        result["fixed_rate_bess_invariance"],
    )
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
