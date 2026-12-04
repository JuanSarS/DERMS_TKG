"""Collect sanitized, reproducible final-review evidence, without copying credentials or databases."""

import csv
import json
import shutil
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOTOR = Path("C:/Universidad/Monitoria/DT_OpenDSS_cloud")
OUT = ROOT / "docs/final_user_review"
LAB = ROOT / "data/runtime/review_checked"


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf8")


def main():
    evidence = OUT / "EVIDENCIAS_MANUALES"
    evidence.mkdir(exist_ok=True)
    for name in [
        "commands_log",
        "manual_electrical",
        "preflight",
        "native_study_request",
        "native_series",
        "rdf_asof",
        "no_data",
        "explanation",
        "initial_storage",
        "session_storage_unchanged",
        "missing_model_data",
        "capabilities",
    ]:
        shutil.copyfile(LAB / "manual_checks" / f"{name}.json", evidence / f"{name}.json")
    for name in ["no_feasible", "window_changed"]:
        result = read(LAB / "manual_checks" / f"{name}.json")
        write(
            evidence / f"{name}_summary.json",
            {
                "status": result["status"],
                "request_id": result["request_id"],
                "request": result["request"],
                "controls": result["controls"],
                "candidates": [
                    {
                        "candidate_id": c["candidate_id"],
                        "assessment": c["assessment"],
                        "plans": c.get("plans"),
                    }
                    for c in result["candidates"]
                ],
                "full_local_evidence": str(LAB / "manual_checks" / f"{name}.json"),
            },
        )
    shutil.copyfile(
        LAB / "ollama_validation/ollama_real_results.json", evidence / "ollama_repeated_real.json"
    )
    for name in ["frontend_tests.log", "biome.log", "vite_build_final.log", "pytest_final.log"]:
        shutil.copyfile(LAB / name, evidence / name)
    suite = {}
    for label, path in [
        ("motor", MOTOR / "docs/validation/manual_review_motor_tests.xml"),
        ("derms", OUT / "derms_tests.xml"),
    ]:
        item = ET.parse(path).getroot().find("testsuite").attrib
        suite[label] = {
            key: item[key] for key in ["tests", "failures", "errors", "skipped", "time"]
        }
    global_ruff = read(MOTOR / "data/runtime/review_global_ruff.json")
    ui = {
        "status": "PASS_MANUAL_UI",
        "browser_url": "http://127.0.0.1:5173",
        "observed": [
            "preflight READY, 15 customers, 3 Storage",
            "new B0/B1/B2 run from form",
            "Ollama explanation button rendered cited JSON",
        ],
        "run_id": "106d9358-ce70-494e-ac7b-4dbe419eccf7",
        "wall_seconds": 15.6212707,
        "real_inference": {
            "model": "llama3.2:latest",
            "endpoint": "/api/chat",
            "wall_seconds": 1.1704123,
            "prompt_eval_count": 1131,
            "eval_count": 73,
        },
        "csv_browser_download": "NOT_CONFIRMED; browser tool timed out; file/API exports PASS",
        "png_browser_download": "NOT_RUN; offline pdftoppm PNG export PASS",
    }
    write(evidence / "UI_VERIFICATION.json", ui)
    regression = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "source_date_local": "2026-12-03 America/Bogota",
        "initial_commits": {
            "motor": "8c9dfc6ae87544f8e9891930aca5a9d1623e3e7f",
            "derms": "a4a11788257dd06d17a2d7691c173029e46edf4d",
        },
        "pytest": suite,
        "javascript": {"passed": 2, "failed": 0},
        "biome": {"status": "PASS", "files": 26},
        "vite": {"status": "PASS", "modules": 29, "bundle_kb": 709.90, "warning": "chunk >500 kB"},
        "ruff": {
            "derms": {"status": "PASS", "findings": len(read(LAB / "derms_ruff.json"))},
            "motor_changed_files": "PASS E4,E7,E9,F,I",
            "motor_global": {
                "status": "FAIL_HISTORICAL_DEBT",
                "findings": len(global_ruff),
                "by_code": dict(Counter(x["code"] for x in global_ruff)),
            },
        },
        "real_ollama": {
            "status": "PASS",
            "cases": 20,
            "real_inferences": 15,
            "model": "llama3.2:latest",
            "installed_version": "0.40.19",
        },
        "manual_checks": {"status": "PASS", "checks": 17},
        "authenticated_http": read(LAB / "http_summary.json"),
        "annual": "Canonical equivalent evidence verified; 9 sensitivity evaluations replayed; three annual QSTS NOT_REEXECUTED",
        "ui": ui,
        "not_run": [
            "AWS",
            "Docker build",
            "multi-host/stateful failover",
            "fresh Windows installation",
            "physical Ctrl+C key",
            "rollback",
            "another model download",
        ],
        "editable_formats": "MD report/guide and TEX digest; DOCX not delivered because no validated Word/LibreOffice renderer was available",
        "secrets": "No local access file, credentials, SQLite or full RDF dump included in tracked review package",
    }
    write(OUT / "REGRESION_FINAL.json", regression)
    rows = [
        (
            "Motor regression",
            "PASS",
            "unit/integration",
            "../validation/manual_review_motor_tests.xml",
            "111 passed",
            "Review test scope",
        ),
        (
            "DERMS regression",
            "PASS",
            "unit/native integration",
            "derms_tests.xml",
            "66 passed; 0 skipped",
            "Review test scope",
        ),
        (
            "Ollama real SQL/RDF",
            "PASS",
            "LLM real",
            "EVIDENCIAS_MANUALES/ollama_repeated_real.json",
            "20 cases;15 real inferences",
            "Review cited facts; compound questions can omit metrics",
        ),
        (
            "Evidence scope and injection",
            "PASS",
            "LLM real/negative",
            "EVIDENCIAS_MANUALES/ollama_repeated_real.json",
            "foreign run/candidate/time rejected; unknown asset NO_DATA",
            "No causal interpretation beyond evidence",
        ),
        (
            "Transformers and native reliability",
            "PASS",
            "native local",
            "EVIDENCIAS_MANUALES/preflight.json",
            "12 lines;3 transformers;15 experimental customers",
            "Parameters ASSUMED, not field calibration",
        ),
        (
            "Storage and independent candidates",
            "PASS",
            "native HTTP",
            "EVIDENCIAS_MANUALES/native_series.json",
            "24h portfolio plus 2-step audit; initial states equivalent",
            "Distinguish PLANNED and observed SOC",
        ),
        (
            "TKG affects decisions",
            "PASS",
            "native HTTP/SPARQL",
            "EVIDENCIAS_MANUALES/window_changed_summary.json",
            "removing availability event changes plans",
            "Constraint is assumed, not measured",
        ),
        (
            "RDF persistence/as-of",
            "PASS",
            "SQL/RDF integration",
            "EVIDENCIAS_MANUALES/rdf_asof.json",
            "UNAVAILABLE at 17:30; historical states retained",
            "Not full knownAt bitemporal research dataset",
        ),
        (
            "No feasible candidate",
            "PASS",
            "negative native",
            "EVIDENCIAS_MANUALES/no_feasible_summary.json",
            "demand 1.2 rejects decisions",
            "Retain violations",
        ),
        (
            "Missing model data",
            "PASS",
            "negative native",
            "EVIDENCIAS_MANUALES/missing_model_data.json",
            "specific fields, element and unit",
            "Supply original ratings/provenance",
        ),
        (
            "Idempotency and HTTP409",
            "PASS",
            "native independent processes",
            "EVIDENCIAS_MANUALES/commands_log.json",
            "same ID/same body same job; altered body409",
            "Reconcile before retry",
        ),
        (
            "Normal frontend and real explanation",
            "PASS",
            "manual UI",
            "EVIDENCIAS_MANUALES/UI_VERIFICATION.json",
            "5173->8088->19101->19100",
            "Personal review next",
        ),
        (
            "CSV browser download",
            "NOT_RUN",
            "browser automation",
            "EVIDENCIAS_MANUALES/UI_VERIFICATION.json",
            "NOT_CONFIRMED: tool timeout",
            "Check browser downloads manually; file/API export passed",
        ),
        (
            "Offline CSV/JSON/PDF/PNG",
            "PASS",
            "local artifact",
            "../../data/runtime/review_checked/export/reproduction_manifest.json",
            "exports and hashes generated",
            "Use new output folder",
        ),
        (
            "Annual canonical verification",
            "PASS",
            "historical native evidence",
            "../../docs/publication/EVIDENCE_FOR_DIGEST/canonical_annual_results.json",
            "26280 converged steps; no new annual execution",
            "Full-year rerun optional if inputs change",
        ),
        (
            "Annual full physical feasibility",
            "FAIL",
            "native annual",
            str(MOTOR / "docs/research/evidence/annual_summary.json"),
            "overload remains 2293/2285h vs2347",
            "Mitigation only; do not claim full feasibility",
        ),
        (
            "Calibrated SAIDI/SAIFI benefit",
            "BLOCKED",
            "scientific",
            "INFORME_TOTAL_DEL_PROTOTIPO_OPENDSS_DERMS_TKG.md",
            "missing failure history/hotspot calibration",
            "Obtain original engineering and field data",
        ),
        (
            "Exact TYN_201 reproduction",
            "BLOCKED",
            "scientific",
            "INFORME_TOTAL_DEL_PROTOTIPO_OPENDSS_DERMS_TKG.md",
            "original feeder/profiles/locations absent",
            "Obtain original sources/licence/revision",
        ),
        (
            "Thermal ageing real",
            "BLOCKED",
            "scientific",
            "INFORME_TOTAL_DEL_PROTOTIPO_OPENDSS_DERMS_TKG.md",
            "NOT_EVALUATED without hotspot/reference",
            "Obtain documented thermal parameters",
        ),
        (
            "Native terminal energy target",
            "NOT_RUN",
            "deferred extension",
            "INFORME_TOTAL_DEL_PROTOTIPO_OPENDSS_DERMS_TKG.md",
            "70% initial target enforced only in PLANNED MILP",
            "Add native terminal target if required",
        ),
        (
            "PV/flex actuation",
            "NOT_RUN",
            "not actuated",
            "INFORME_TOTAL_DEL_PROTOTIPO_OPENDSS_DERMS_TKG.md",
            "PV observed; no optimized PV/flex actuation",
            "Do not claim control",
        ),
        (
            "Ruff changed motor / DERMS",
            "PASS",
            "static",
            "REGRESION_FINAL.json",
            "new code clean",
            "Keep historical debt separate",
        ),
        (
            "Ruff global motor",
            "FAIL",
            "historical static debt",
            "REGRESION_FINAL.json",
            "121 existing findings",
            "Separate cleanup review",
        ),
        (
            "JS/Biome/Vite",
            "PASS",
            "frontend",
            "EVIDENCIAS_MANUALES/vite_build_final.log",
            "2 tests;26 files;29 modules",
            "Bundle warning >500 kB",
        ),
        (
            "AWS and stateful failover",
            "NOT_RUN",
            "external runtime",
            "REGRESION_FINAL.json",
            "no deployment, no resource mutations",
            "Separate authorization/testing",
        ),
        (
            "Fresh installation/rollback",
            "NOT_RUN",
            "Windows operations",
            "GUIA_PRUEBAS_Y_OPERACION_WINDOWS.md",
            "existing dependencies used; no rollback executed",
            "Review before altering machine",
        ),
        (
            "IASAM digest format",
            "PASS",
            "PDF visual/metadata",
            "../publication/IASAM2027_DIGEST/DIGEST_VALIDATION.md",
            "4 pages; anonymous; editable TEX",
            "Human scientific review; no submission",
        ),
    ]
    with (OUT / "MATRIZ_TRAZABILIDAD_Y_LIMITACIONES.csv").open(
        "w", newline="", encoding="utf8"
    ) as f:
        w = csv.writer(f)
        w.writerow(["area", "status", "validation_level", "evidence", "observed", "next_decision"])
        w.writerows(rows)
    print("Sanitized evidence and acceptance matrix written")


if __name__ == "__main__":
    main()
