"""Rebuild reports offline from immutable native JSONL, validating hashes and units."""

import argparse
import csv
import hashlib
import json
import math
import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path

from rdflib import RDF, Graph, Literal, URIRef

from backend.app.services.research_case_c import TKG, CaseGraph
from backend.app.settings import ROOT
from scripts.case_c_native_validation import validate
from scripts.case_c_remote import analyse_series, export, table, write


def seed_observation(folder):
    """Run while baseline is recorded and before a later candidate is submitted."""
    pf = json.loads((folder / "model_inputs.json").read_text(encoding="utf8"))
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf8"))
    with (folder / "profile.csv").open(encoding="utf-8-sig") as f:
        profile = list(csv.DictReader(f))
    graph = CaseGraph(pf, manifest["run_id"], profile[0]["timestamp"], manifest["hours"])
    candidates = graph.candidates(manifest["hours"])
    observation = None
    with (folder / "idle_NOMINAL_ASSUMED/series.jsonl").open(encoding="utf8") as f:
        for line in f:
            row = json.loads(line)
            asset = next(a for a in row["assets"] if a["asset_id"] == "Line.650632")
            if asset["utilization"] > 1:
                observation = row, asset
                break
    if observation is None:
        raise ValueError("No observed head overload in baseline")
    row, asset = observation
    event = graph.ns["baseline-observation/" + manifest["run_id"]]
    graph.add(event, RDF.type, TKG.OverloadInterval)
    graph.add(event, TKG.affectedBranch, graph.asset(asset["asset_id"]))
    graph.add(event, TKG.utilization, Literal(asset["utilization"]))
    graph.interval(
        event,
        datetime.fromisoformat(row["interval_start_local"]),
        datetime.fromisoformat(row["interval_start_local"]) + timedelta(hours=1),
        "OBSERVED_FROM_OPENDSS",
    )
    observed_at = datetime.now(UTC).isoformat()
    pending = []
    for c in candidates:
        if c["candidate_id"] == "idle" or not c["admissible"]:
            continue
        if (folder / (c["candidate_id"] + "_NOMINAL_ASSUMED/request.json")).exists():
            continue
        graph.add(event, TKG.guidesCandidate, URIRef(c["uri"]))
        graph.add(URIRef(c["uri"]), TKG.filterRecordedAt, Literal(observed_at))
        pending.append(c["candidate_id"])
    graph.g.serialize(folder / "pre_evaluation_overload_trace.ttl", format="turtle")
    write(
        folder / "causal_filter.json",
        {
            "recorded_utc": observed_at,
            "baseline_step": row["step"],
            "baseline_series": "idle_NOMINAL_ASSUMED/series.jsonl",
            "event_uri": str(event),
            "utilization": asset["utilization"],
            "candidates_not_yet_submitted": pending,
            "purpose": "Re-evaluate RDF gate using actual baseline overload before subsequent native jobs",
        },
    )
    print("PRE_EVALUATION_OVERLOAD_GATE", pending, flush=True)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--engine-repo", type=Path)
    p.add_argument("--seed-observation", action="store_true")
    args = p.parse_args()
    folder = args.folder.resolve()
    if args.seed_observation:
        seed_observation(folder)
        return
    if not args.engine_repo:
        raise ValueError("--engine-repo required for real analytical validation")
    pf = json.loads((folder / "model_inputs.json").read_text(encoding="utf8"))
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf8"))
    candidates = json.loads((folder / "candidates.json").read_text(encoding="utf8"))
    selected = json.loads((folder / "selected_action.json").read_text(encoding="utf8"))
    with (folder / "profile.csv").open(encoding="utf-8-sig") as f:
        profile = list(csv.DictReader(f))
    graph = CaseGraph(pf, manifest["run_id"], profile[0]["timestamp"], manifest["hours"])
    graph.candidates(manifest["hours"])
    prior_graph = folder / "pre_evaluation_overload_trace.ttl"
    if prior_graph.exists():
        # Reuse stable resource IDs and original timestamped pre-evaluation evidence.
        graph.g += Graph().parse(prior_graph, format="turtle")
    summaries, analysed, integrity = [], {}, []
    for c in candidates:
        if not c["admissible"]:
            assert not list(folder.glob(c["candidate_id"] + "_*/job.json")), (
                "Rejected candidate was simulated"
            )
    for path in sorted(folder.glob("*/summary.json")):
        r = json.loads(path.read_text(encoding="utf8"))
        c = next(c for c in candidates if c["candidate_id"] == r["candidate_id"])
        series = path.parent / "series.jsonl"
        assert hashlib.sha256(series.read_bytes()).hexdigest() == r["series_sha256"], (
            "Series hash mismatch"
        )
        assert r["model_fingerprint"] == pf["model_fingerprint"], "Model differs"
        assert r["initial_storage"] == pf["storage"], "Initial SOC differs"
        assert r["reliability"]["zone"]["customers"] == pf["customers"], "Customer count differs"
        assert r["baseline_reliability"]["zone"] == pf["zone_validation"]["zone"], (
            "Fixed baseline differs"
        )
        readback = analyse_series(series, c)
        assert readback["steps"] == len(profile) and readback["converged"], "Incomplete series"
        assert all(
            abs(
                sum(a[k] for k in ("h_le1", "h_0_10", "h_10_30", "h_30_50", "h_gt50"))
                - len(profile)
            )
            < 1e-8
            for a in readback["assets"]
        ), "Incomplete asset exposure"
        summaries.append(r)
        if r["sensitivity"] == "NOMINAL_ASSUMED":
            analysed[c["candidate_id"]] = readback
        # Independent dimensional replay from native utilization bands.
        coefficients = {
            "LOW": [5e-6, 1e-7, 1e-5, 1e-4],
            "NOMINAL_ASSUMED": [5e-6, 2.55e-6, 3e-5, 3e-4],
            "HIGH": [5e-6, 5e-6, 5e-5, 5e-4],
        }[r["sensitivity"]]
        for a in r["assets"]:
            if a["asset_type"] != "Line":
                assert a["fault_rate_used"] == a["fault_rate_base"], (
                    "Transformer changed without thermal data"
                )
                continue
            exposure = next(x for x in readback["assets"] if x["asset_id"] == a["asset_id"])
            integral = sum(
                exposure[k] * v
                for k, v in zip(["h_0_10", "h_10_30", "h_30_50", "h_gt50"], coefficients)
            )
            expected = a["fault_rate_base"] + integral / 8760 / 5280
            if len(profile) == 8760:
                assert math.isclose(expected, a["fault_rate_used"], abs_tol=1e-14, rel_tol=1e-10), (
                    "Rate units/policy mismatch"
                )
            assert a["fault_rate_used"] >= a["fault_rate_base"], "Rate decreased"
        integrity.append(
            {
                "job_id": r["job_id"],
                "candidate_id": c["candidate_id"],
                "sensitivity": r["sensitivity"],
                "native_steps": readback["steps"],
                "sha256": r["series_sha256"],
                "status": "PASS",
            }
        )
    write(folder / "data_integrity.json", integrity)
    native = validate(args.engine_repo.resolve())
    write(folder / "analytical_native_validation.json", native)
    certs = {
        c["id"]: c for c in json.loads((folder / "certificates.json").read_text(encoding="utf8"))
    }

    def cert(n, ok, criterion, evidence):
        key = next(k for k in certs if k.startswith(f"CERT{n:02}_"))
        certs[key].update(
            status="PASS" if ok else "FAIL",
            criterion=criterion,
            evidence=evidence,
            verified_utc=datetime.now(UTC).isoformat(),
        )
        write(folder / (key + ".json"), certs[key])

    export(folder, graph, pf, summaries, analysed, candidates, selected, manifest, cert)
    # Figure 2 uses actual identifiers; it is a view of this run's RDF evidence.
    trace_figure(folder, candidates, summaries, selected)
    # Structural trace and the ordering of the actual baseline gate are independent checks.
    gate_path = folder / "causal_filter.json"
    causal = json.loads(gate_path.read_text(encoding="utf8")) if gate_path.exists() else {}
    causal_candidates = causal.get("candidates_not_yet_submitted", [])
    if causal_candidates:
        gate_time = datetime.fromisoformat(causal["recorded_utc"]).timestamp()
        for cid in causal_candidates:
            assert (
                folder / (cid + "_NOMINAL_ASSUMED/request.json")
            ).stat().st_mtime >= gate_time, "Overload gate was recorded after candidate submission"
    key = next(k for k in certs if k.startswith("CERT05"))
    certs[key]["evidence"]["pre_evaluation_gate_candidates"] = causal_candidates
    if not causal_candidates:
        certs[key]["status"] = "FAIL"
        certs[key]["evidence"]["reason"] = (
            "Structural trace exists but baseline-observation gate ordering unverified"
        )
    write(folder / (key + ".json"), certs[key])
    write(folder / "certificates.json", list(certs.values()))
    write(folder / "physical_readback.json", analysed)
    # Include an explicit static C0 row in the digest lookup table.
    with (folder / "table_digest.csv").open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    z = pf["zone_validation"]["zone"]
    baseline_row = {k: "NOT_EVALUATED_STATIC_BASELINE" for k in rows[0]}
    baseline_row.update(
        Case="C0_FIXED_RATE",
        Candidate="fixed",
        Sensitivity="BASE",
        RawCandidates=len(candidates),
        TKGAdmissible=sum(c["admissible"] for c in candidates),
        OpenDSSRuns=1,
        DeltaLambda=0,
        SAIFI=z["saifi_interruptions_per_customer_year"],
        SAIDI=z["saidi_hours_per_customer_year"],
        Status="NATIVE_FIXED_RATE_BASELINE",
        TraceComplete=True,
    )
    table(folder / "table_digest.csv", [baseline_row, *rows])
    write(
        folder / "settings.json",
        {
            "voltage_limits_pu": [0.95, 1.05],
            "max_utilization": 1,
            "weights": [0.5, 0.5],
            "bins": [1, 1.1, 1.3, 1.5],
            "fault_rate_native_unit": "failures/ft/year",
            "DeltaLambda_digest_unit": "failures/year summed over line lengths",
            "sensitivity": "NOT_CALIBRATED",
            "timezone": "America/Bogota",
            "rate_normalization_hours": 8760,
        },
    )
    (folder / "model_fingerprint").write_text(pf["model_fingerprint"] + "\n", encoding="utf8")
    shutil.copyfile(ROOT / "docs/research_case_c/SOURCE_AUDIT.md", folder / "SOURCE_AUDIT.md")
    snapshots = folder / "implementation"
    snapshots.mkdir(exist_ok=True)
    sources = [
        ROOT / p
        for p in [
            "backend/app/services/research_case_c.py",
            "scripts/case_c_remote.py",
            "scripts/case_c_report.py",
            "scripts/case_c_native_validation.py",
            "scripts/run_case_c.ps1",
            "scripts/setup_case_c.ps1",
            "requirements-case-c.lock.txt",
        ]
    ]
    codehash = {}
    for source in sources:
        shutil.copyfile(source, snapshots / source.name)
        codehash[str(source.relative_to(ROOT))] = hashlib.sha256(source.read_bytes()).hexdigest()
    manifest.update(
        implementation_sha256=codehash,
        implementation_status="UNCOMMITTED_LOCAL_CHANGES",
        status="COMPLETED"
        if all(c["status"] == "PASS" for c in certs.values())
        else "COMPLETED_WITH_LIMITATIONS",
        report_verified_utc=datetime.now(UTC).isoformat(),
    )
    aws_path = ROOT / "data/runtime/case_c/aws_readonly.json"
    if aws_path.exists():
        aws = json.loads(aws_path.read_text(encoding="utf8"))
        if aws.get("status") == "PASS" and aws.get("public_origin") == manifest["base_url"]:
            shutil.copyfile(aws_path, folder / "aws_readonly.json")
            manifest["deployment_reference"] = {
                "scope": aws["sha_scope"],
                "images": [image for service in aws["services"] for image in service["images"]],
            }
    write(
        folder / "sources.json",
        {
            "audit": "SOURCE_AUDIT.md",
            "audit_sha256": hashlib.sha256((folder / "SOURCE_AUDIT.md").read_bytes()).hexdigest(),
            "original_references": [
                "https://doi.org/10.1049/iet-gtd.2013.0085",
                "https://doi.org/10.1109/PTC.2017.7980857",
                "https://doi.org/10.1109/GridEdge54130.2023.10102733",
                "https://standards.ieee.org/ieee/C57.91/7163/",
                "https://standards.ieee.org/ieee/286/10207/",
                "https://opendss.epri.com/DoReliabilityCalc.html",
                "https://opendss.epri.com/FaultRate.html",
            ],
            "coefficients": "UNCALIBRATED_SENSITIVITY",
            "private_manuscript_extraction": "data/runtime/case_c/manuscript_extraction.json (not redistributed)",
        },
    )
    write(
        folder / "mapping_audit.json",
        {
            "policy": "DEPLOYED_EQ4_ANNUAL_RATE_ASSUMPTION",
            "calibrated": False,
            "zero_stress_increment": 0,
            "nonnegative_increment": True,
            "monotonic_with_exposure_hours_at_fixed_band": True,
            "monotonic_with_utilization": {"LOW": False, "NOMINAL_ASSUMED": False, "HIGH": True},
            "counterexample": {"u_1.05_kappa": 5e-6, "u_1.20_nominal_kappa": 2.55e-6},
            "reason": "Unpublished 0-10% band uses slight_upper_bound; preserve deployed mapping and disclose discontinuity",
            "decision": "Do not claim calibrated or generally monotonic thermal failure model; no feasible C2 was found",
        },
    )
    for c in certs.values():
        c.update(
            model_fingerprint=pf["model_fingerprint"],
            engine_version=pf["engine_version"],
            source_audit="SOURCE_AUDIT.md",
            manifest="manifest.json",
            implementation_sha256=codehash,
            reproduce_command=".\\scripts\\run_case_c.ps1",
        )
        write(folder / (c["id"] + ".json"), c)
    write(folder / "certificates.json", list(certs.values()))
    write(folder / "manifest.json", manifest)
    validation_folder = folder / "validation"
    validation_folder.mkdir(exist_ok=True)
    for name in ["derms_tests.log", "snapshot_wss.log", "qsts_rest.log", "qsts_wss.log"]:
        path = ROOT / "data/runtime/case_c" / name
        if path.exists():
            shutil.copyfile(path, validation_folder / name)
    extraction = ROOT / "data/runtime/case_c/manuscript_extraction.json"
    if extraction.exists():
        source = json.loads(extraction.read_text(encoding="utf8"))
        write(
            folder / "manuscript_identity.json",
            {
                "sha256": source["sha256"],
                "filename": Path(source["path"]).name,
                "inspection": source["inspection"],
                "content_redistributed": False,
            },
        )
    report_text(folder, manifest, certs, summaries, analysed, selected)
    # Hash inventory covers all deliverables, excluding itself.
    hashes = {
        str(f.relative_to(folder)): hashlib.sha256(f.read_bytes()).hexdigest()
        for f in folder.rglob("*")
        if f.is_file() and f.name != "artifact_hashes.json"
    }
    write(folder / "artifact_hashes.json", hashes)
    print("OFFLINE_REPORT", manifest["status"], len(summaries), "native annual runs")
    for c in certs.values():
        print(c["id"], c["status"])


def report_text(folder, manifest, certs, summaries, analysed, selected):
    if not manifest["complete_calendar_year"]:
        text = (
            "# Ventana de exposición\n\nWINDOW_EXPOSURE_ONLY. "
            f"Se evaluaron {manifest['hours']} horas, sin extrapolar a un año. "
            "No se publican tasas ni SAIDI/SAIFI derivados de estrés anual. "
            "El baseline estático C0 es independiente de la longitud de esta ventana. "
            "Ver reliability_results.csv, physical_readback.json y certificates.json.\n"
        )
        (folder / "RESULTS.md").write_text(text, encoding="utf8")
        return
    c1 = next(
        r
        for r in summaries
        if r["candidate_id"] == "idle" and r["sensitivity"] == "NOMINAL_ASSUMED"
    )
    compare = next(
        r
        for r in summaries
        if r["candidate_id"] == selected["diagnostic_comparator"]
        and r["sensitivity"] == "NOMINAL_ASSUMED"
    )
    baseline = c1["baseline_reliability"]["zone"]
    lines = [
        "# Resultado verificable del caso C",
        "",
        manifest["title"],
        "",
        f"Ejecución `{manifest['run_id']}`. Estado: **{manifest['status']}**.",
        "",
        f"Se completaron {len(summaries)} trabajos OpenDSS reales de 8760 pasos: {sum(r['total_steps'] for r in summaries)} solves horarios convergentes. "
        "Mismo alimentador experimental, perfil analítico 2025, 15 clientes, tasas/reparaciones/protecciones y SOC inicial verificados. "
        "El perfil anual es supuesto, no medición de demanda real.",
        "",
        "**No hay candidata físicamente factible** entre las cinco evaluadas: se mantienen violaciones de tensión/corriente. "
        "El TKG rechazó además el control indisponible antes de enviarlo al motor. "
        "No se recomienda una acción ni se afirma un óptimo global.",
        "",
        "| Caso | SAIFI [interrupciones/cliente/año] | SAIDI [h/cliente/año] | Dictamen |",
        "|---|---:|---:|---|",
        f"| C0_FIXED_RATE | {baseline['saifi_interruptions_per_customer_year']:.12f} | {baseline['saidi_hours_per_customer_year']:.12f} | Baseline nativo |",
    ]
    for r, name in [(c1, "C1_STRESS_NO_DER"), (compare, "C2 evaluada: " + compare["candidate_id"])]:
        z = r["reliability"]["zone"]
        lines.append(
            f"| {name} | {z['saifi_interruptions_per_customer_year']:.12f} | {z['saidi_hours_per_customer_year']:.12f} | {r['operational_status']} |"
        )
    lines += [
        "",
        "Los valores C1/C2 de esta tabla son NOMINAL_ASSUMED. C2 es un comparador rechazado, "
        "no una decisión seleccionada. Los rangos LOW/HIGH están en `reliability_results.csv`. "
        "El cambio entre C1 y C2 es muy pequeño y no demuestra una mejora operativa admisible.",
        "",
        "| Certificado | Estado |",
        "|---|---|",
    ]
    lines += [f"| [{c['id']}]({c['id']}.json) | {c['status']} |" for c in certs.values()]
    lines += [
        "",
        "CERT04 falla por los límites físicos. CERT07 no certifica beneficio anual admisible, "
        "aunque la cobertura anual y las sensibilidades se completaron. CERT06 incluye un circuito analítico "
        "OpenDSS real (SAIFI=0.3; SAIDI=0.8) y la invariancia de índices ante BESS con tasas/topología fijas.",
        "",
        "Los despachos de descarga se midieron con `observed_kw` y SOC. La carga puede saturarse a capacidad; "
        "los conteos completos de tracking/limitación están en `physical_readback.json`. "
        "El SOC proyectado del plan es una aproximación y no sustituye el nativo.",
        "",
        "La política desplegada es no calibrada y tiene una discontinuidad en 0–10%/10–30% para LOW/NOMINAL; "
        "ver `mapping_audit.json` y `SOURCE_AUDIT.md`. No es lícito interpretar estos índices como interrupciones "
        "observadas. Transformadores: TRANSFORMER_AGING_NOT_EVALUATED por falta de datos térmicos.",
        "",
        "El grafo `trace.ttl` es único y contiene activos con URIs persistentes por huella del modelo, "
        "restricción temporal, estados, candidatas, trabajos, tasas, fuentes y decisiones. "
        "`pre_evaluation_overload_trace.ttl` y `causal_filter.json` conservan la evidencia de sobrecarga del baseline "
        "antes del envío de la candidata combinada; `provenance.sparql` verifica la cadena final. "
        "El resto de candidatas se filtró por conectividad, disponibilidad, SOC y potencia antes de sus trabajos.",
        "",
        "## Reproducir",
        "",
        "Desde `C:\\Universidad\\Maestria\\DERMS_TKG`:",
        "",
        "```powershell",
        ".\\scripts\\run_case_c.ps1",
        "```",
        "",
        "Reconstruir el reporte desde evidencia local sin repetir el año:",
        "",
        "```powershell",
        f".\\.venv-case-c\\Scripts\\python.exe -X utf8 -m scripts.case_c_report '{folder}' --engine-repo 'C:\\Universidad\\Monitoria\\DT_OpenDSS_cloud'",
        "```",
        "",
        "Detalles de instalación y recuperación: `docs/research_case_c/REPRODUCE.md`. "
        "El entorno usa Python del usuario; no depende de OpenAI.CodexPrimaryRuntime. "
        "Las series JSONL quedan locales y se excluyen de Git por tamaño.",
        "",
        "## Código y evidencia",
        "",
        f"Commit base DERMS: `{manifest['derms_commit']}`. "
        f"Referencia local motor: `{manifest['engine_local_commit']}`. Cambios locales sin commit/push. "
        "`implementation/` y `manifest.json` identifican por SHA-256 el código utilizado para reconstruir "
        "el reporte; cada request guarda el plan exacto evaluado. La verificación AWS es solo de lectura, "
        "con tags/digests reales, sin despliegue ni cambios de recursos.",
        "",
        "Antes del digest queda resolver la elección/calibración dimensional de κ, la discontinuidad del mapeo "
        "y una familia de acciones que satisfaga los límites físicos existentes; se necesitan temperaturas/constantes "
        "independientes si se desea afirmar envejecimiento térmico de transformadores. "
        "No se cambian ratings, reguladores ni criterios de aceptación para forzar un PASS.",
        "",
    ]
    (folder / "RESULTS.md").write_text("\n".join(lines), encoding="utf8")


def trace_figure(folder, candidates, summaries, selected):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    r = next(
        r
        for r in summaries
        if r["candidate_id"] == "combined" and r["sensitivity"] == "NOMINAL_ASSUMED"
    )
    rejected = next(c for c in candidates if not c["admissible"])
    fig, ax = plt.subplots(figsize=(15, 5))
    nodes = [
        (0, 1, "Observed overload\nLine.650632"),
        (1, 1, "Topology / Storage\narea_a, area_b, central"),
        (2, 1, "Temporal / energy gate\ncombined: ADMISSIBLE"),
        (3, 1, "Native QSTS\n" + r["job_id"][:8] + f" / {r['total_steps']} steps"),
        (4, 1, "Exposure / rate\nNOMINAL_ASSUMED"),
        (
            5,
            1,
            "Native reliability\n"
            + selected["status"].replace("_CANDIDATE", "\nCANDIDATE").replace("_", " "),
        ),
        (1, 0, "Maintenance event\n[start,end)"),
        (2, 0, rejected["candidate_id"] + ": unavailable\nNo OpenDSS job"),
    ]
    for x, y, label in nodes:
        ax.text(
            x,
            y,
            label,
            ha="center",
            va="center",
            fontsize=8,
            bbox={"boxstyle": "round", "facecolor": "#fae1db" if y == 0 else "#dcecf6"},
        )
    for i in range(5):
        ax.annotate("", (i + 0.65, 1), (i + 0.35, 1), arrowprops={"arrowstyle": "->"}, zorder=0)
    ax.annotate(
        "", (1.65, 0), (1.35, 0), arrowprops={"arrowstyle": "->", "color": "#bb3333"}, zorder=0
    )
    ax.set(xlim=(-0.6, 5.6), ylim=(-0.7, 1.7))
    ax.axis("off")
    fig.savefig(folder / "rdf_trace.png", dpi=300, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    main()
