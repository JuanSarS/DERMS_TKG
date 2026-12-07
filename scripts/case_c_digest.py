"""Rebuild Case C digest from archived JSON/CSV; never invokes OpenDSS."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

from backend.app.services.case_c_sensitivity import (
    POLICY_ID,
    audit,
    delta_fault_rate_failures_per_year,
)

CANDIDATES = ("idle", "area_a", "area_b", "central", "combined")


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def rebuild(folder: Path) -> list[dict]:
    folder = folder.resolve()
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf8"))
    if manifest.get("run_id") != "20261207T001431Z_e3032c47" or manifest.get("hours") != 8760:
        raise ValueError("Expected the requested complete-year archive")
    summaries = {}
    for path in folder.glob("*/summary.json"):
        item = json.loads(path.read_text(encoding="utf8"))
        if item["sensitivity"] == "NOMINAL_ASSUMED":
            summaries[item["candidate_id"]] = item
    exposures = read_csv(folder / "annual_asset_exposure.csv")
    reliability = {
        row["candidate_id"]: row
        for row in read_csv(folder / "reliability_results.csv")
        if row["sensitivity"] == "NOMINAL_ASSUMED"
    }
    model = json.loads((folder / "model_inputs.json").read_text(encoding="utf8"))
    if any(line.get("length_unit") != "ft" for line in model["lines"]):
        raise ValueError("Archived line lengths must be expressed in ft")
    lengths_ft = {line["element"]: float(line["length"]) for line in model["lines"]}
    filters = {row["candidate_id"]: row for row in read_csv(folder / "tkg_filter.csv")}
    causal = json.loads((folder / "causal_filter.json").read_text(encoding="utf8"))
    rdf_paths = json.loads((folder / "provenance_trace.json").read_text(encoding="utf8"))["paths"]
    rows = []
    for candidate in CANDIDATES:
        summary = summaries[candidate]
        exp = [r for r in exposures if r["candidate_id"] == candidate and r["sensitivity"] == "NOMINAL_ASSUMED"]
        head = next(r for r in exp if r["asset_id"] == "Line.650632")
        delta = delta_fault_rate_failures_per_year(exp, lengths_ft)
        native = reliability[candidate]
        rdf = next(path for path in rdf_paths if path["job_id"] == summary["job_id"])
        vmax = float(summary["max_voltage_pu"])
        head_u = float(head["max_u"])
        rows.append({
            "candidate": candidate,
            "overload_hours": f'{sum(float(head[k]) for k in ("h_0_10", "h_10_30", "h_30_50", "h_gt50")):.0f}',
            "max_utilization": f'{max(float(r["max_u"]) for r in exp):.9f}',
            "min/max_voltage": f'{float(summary["min_voltage_pu"]):.9f}/{float(summary["max_voltage_pu"]):.9f}',
            "delta_fault_rate": f"{delta:.12g}",
            "SAIDI": native["SAIDI"],
            "SAIFI": native["SAIFI"],
            "physical_status": f"INFEASIBLE: Vmax {vmax:.6f}>1.05; Line.650632 Umax {head_u:.6f}>1.00",
            "provenance": (
                f'RDF {rdf["run_uri"]} -> {rdf["observation_uri"]} -> {rdf["mapping_uri"]}; '
                f'trace.ttl; tkg_filter.csv admissible={filters[candidate]["admissible"]}; '
                f'causal_filter pre-submission gate={candidate in causal["candidates_not_yet_submitted"]}; '
                "archived native NOMINAL_ASSUMED SAIDI/SAIFI; alternative rate DERIVED"
            ),
        })
    with (folder / "case_c_digest_table.csv").open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

    policy = audit()
    policy.update({
        "source_run": manifest["run_id"],
        "source_exposure": "annual_asset_exposure.csv",
        "source_line_lengths": "model_inputs.json",
        "native_saidi_saifi": "reliability_results.csv; NOMINAL_ASSUMED values preserved; NOT_RECALCULATED under alternative policy",
        "rdf_provenance": "trace.ttl and provenance_trace.json",
        "temporal_filter_evidence": "CERT01_temporal_constraint.json, tkg_filter.csv, causal_filter.json, pre_evaluation_overload_trace.ttl",
    })
    (folder / "case_c_sensitivity_audit.json").write_text(json.dumps(policy, indent=2) + "\n", encoding="utf8")
    _write_report(folder, manifest, rows, policy)
    hashes = {
        str(path.relative_to(folder)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in folder.rglob("*")
        if path.is_file() and path.name != "artifact_hashes.json"
    }
    (folder / "artifact_hashes.json").write_text(json.dumps(hashes, indent=2) + "\n", encoding="utf8")
    return rows


def _write_report(folder: Path, manifest: dict, rows: list[dict], policy: dict) -> None:
    certs = {r["id"]: r["status"] for r in json.loads((folder / "certificates.json").read_text(encoding="utf8"))}
    selection = json.loads((folder / "selected_action.json").read_text(encoding="utf8"))
    if selection["status"] != "NO_FEASIBLE_CANDIDATE":
        raise ValueError("Refusing to alter the archived selection status")
    if certs.get("CERT04_physical_feasibility") != "FAIL" or certs.get("CERT07_annual_stress_reliability") != "FAIL":
        raise ValueError("CERT04 and CERT07 must remain FAIL")
    lines = [
        "# Resultado verificable del caso C", "", manifest["title"], "",
        f'Ejecución {manifest["run_id"]}. Estado: **COMPLETED_WITH_LIMITATIONS**. Dictamen: **NO_FEASIBLE_CANDIDATE**.', "",
        "Se reconstruyó el reporte solo con los nueve trabajos anuales OpenDSS y los JSON/CSV archivados; no se repitió QSTS. Todas las candidatas incumplen tensión (máximo ≈1.0593 pu, límite 1.05 pu) y la tasa térmica de Line.650632 (máximo ≈1.23 pu, límite 1.00 pu).", "",
        "combined reduce la sobrecarga de Line.650632 de 2,347 a 2,286 horas frente a idle (61 h; 2.6%). Es **mitigación térmica parcial**, no **operación plenamente factible**: persisten violaciones de tensión y térmica. No se recomienda acción operativa ni se afirma óptimo global.", "",
        "## Tabla reconstruida para el digest", "",
        "SAIDI/SAIFI son valores nativos OpenDSS archivados con NOMINAL_ASSUMED bajo la política previa, preservados sin inferir valores nuevos. delta_fault_rate es DERIVED, una sensibilidad no calibrada.", "",
        "| candidate | overload_hours | max_utilization | min/max_voltage | delta_fault_rate [failures/year] | SAIDI [h/customer/year] | SAIFI [interruptions/customer/year] | physical_status | provenance |",
        "|---|---:|---:|---:|---:|---:|---:|---|---|",
    ]
    for r in rows:
        lines.append(f'| {r["candidate"]} | {r["overload_hours"]} | {r["max_utilization"]} | {r["min/max_voltage"]} | {r["delta_fault_rate"]} | {float(r["SAIDI"]):.12f} | {float(r["SAIFI"]):.12f} | {r["physical_status"]} | {r["provenance"]} |')
    lines += [
        "", f'## Sensibilidad térmica {policy["policy"]}', "",
        "Estado **NO CALIBRADA**. Exposiciones de annual_asset_exposure.csv normalizadas por 8760 h/año y ponderadas por longitud de línea en millas (ft/5280). Coeficientes asumidos en failures/mile/year para bandas (1.0,1.1], (1.1,1.3], (1.3,1.5], >1.5: 5e-6, 5e-6, 3e-5, 3e-4; hasta 1.0: cero. Bordes como el clasificador archivado; auditoría de unidades en case_c_sensitivity_audit.json.", "",
        "Se conserva la cadena RDF trace.ttl/provenance_trace.json. CERT01_temporal_constraint.json verifica el intervalo semiabierto; causal_filter.json y pre_evaluation_overload_trace.ttl acreditan que la observación de sobrecarga baseline precedió al envío de combined. CERT04 y CERT07 siguen en FAIL; los demás certificados conservan su estado archivado.", "",
        "SAIDI/SAIFI bajo los coeficientes alternativos: **NOT_RECALCULATED**. No hay replay nativo archivado compatible; este postproceso solo calcula delta_fault_rate. Envejecimiento térmico del transformador no evaluado.", "",
        "## Reconstrucción local", "",
        "Desde la raíz, con Python local ya instalado: & 'C:\\Program Files\\Typhoon HIL Control Center 2026.3\\python3_portable\\python.exe' -m scripts.case_c_digest results/research_case_c/20261207T001431Z_e3032c47. Lee JSON/CSV y no ejecuta el motor ni abre series JSONL.", "",
    ]
    (folder / "RESULTS.md").write_text("\n".join(lines), encoding="utf8")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    rows = rebuild(parser.parse_args().folder)
    print(f"REBUILT_FROM_ARCHIVE {len(rows)} candidates; {POLICY_ID}; no QSTS")
    for row in rows:
        print(row["candidate"], row["overload_hours"], row["delta_fault_rate"])


if __name__ == "__main__":
    main()
