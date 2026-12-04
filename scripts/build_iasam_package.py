"""Publication evidence from canonical native artifacts; no digest or submission."""

import argparse
import csv
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

from reportlab.graphics import renderPDF, renderSVG
from reportlab.graphics.charts.lineplots import LinePlot
from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.pdfgen.canvas import Canvas

ROOT = Path(__file__).resolve().parents[1]
PALETTE = [colors.HexColor(c) for c in ("#126782", "#d1495b", "#39855b", "#875caa")]


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def commit(root):
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()


def chart(title, series, xlabel, ylabel, width=520, height=310, xlabels=None):
    drawing = Drawing(width, height)
    drawing.add(String(45, height - 19, title, fontName="Helvetica-Bold", fontSize=11))
    drawing.add(
        String(45, height - 35, "PUBLIC TEST FEEDER WITH ASSUMPTIONS — experimental", fontSize=8)
    )
    plot = LinePlot()
    plot.x, plot.y, plot.width, plot.height = 55, 65, width - 90, height - 135
    plot.data = [points for _, points in series]
    plot.xValueAxis.labels.fontSize = 8
    plot.yValueAxis.labels.fontSize = 8
    plot.yValueAxis.valueMin = 0
    plot.xValueAxis.valueMin = min(p[0] for _, points in series for p in points)
    plot.xValueAxis.valueMax = max(p[0] for _, points in series for p in points)
    if xlabels:
        plot.xValueAxis.valueSteps = list(range(len(xlabels)))
        plot.xValueAxis.labelTextFormat = lambda value: (
            xlabels[int(value)] if 0 <= int(value) < len(xlabels) else ""
        )
    for i, (name, _) in enumerate(series):
        plot.lines[i].strokeColor = PALETTE[i % len(PALETTE)]
        plot.lines[i].strokeWidth = 1.6
        drawing.add(
            Line(
                60 + i * 140,
                24,
                78 + i * 140,
                24,
                strokeColor=PALETTE[i % len(PALETTE)],
                strokeWidth=2,
            )
        )
        drawing.add(String(82 + i * 140, 21, name, fontSize=8))
    drawing.add(plot)
    drawing.add(String(width / 2, 42, xlabel, textAnchor="middle", fontSize=9))
    drawing.add(String(5, height - 58, ylabel, fontSize=9))
    return drawing


def architecture():
    drawing = Drawing(520, 310)
    drawing.add(
        String(
            25,
            288,
            "Experimental DERMS–TKG / OpenDSS responsibilities",
            fontName="Helvetica-Bold",
            fontSize=12,
        )
    )
    boxes = [
        (20, 190, "DSS / profiles / provenance"),
        (285, 190, "OpenDSS: physical simulation"),
        (20, 80, "Persistent RDF / MILP / candidates"),
        (285, 80, "Native stress / reliability"),
    ]
    for x, y, label in boxes:
        drawing.add(
            Rect(x, y, 220, 60, strokeColor=PALETTE[0], fillColor=colors.HexColor("#eff7fa"))
        )
        drawing.add(String(x + 10, y + 34, label, fontName="Helvetica-Bold", fontSize=10))
    for x1, y1, x2, y2 in [
        (240, 220, 280, 220),
        (395, 185, 395, 145),
        (280, 110, 245, 110),
        (130, 145, 280, 205),
    ]:
        drawing.add(Line(x1, y1, x2, y2, strokeColor=PALETTE[1], strokeWidth=2))
        if x2 > x1:
            points = [x2, y2, x2 - 7, y2 + 4, x2 - 7, y2 - 4]
        elif x2 < x1:
            points = [x2, y2, x2 + 7, y2 + 4, x2 + 7, y2 - 4]
        elif y2 > y1:
            points = [x2, y2, x2 - 4, y2 - 7, x2 + 4, y2 - 7]
        else:
            points = [x2, y2, x2 - 4, y2 + 7, x2 + 4, y2 + 7]
        drawing.add(Polygon(points, fillColor=PALETTE[1], strokeColor=PALETTE[1]))
    drawing.add(String(30, 165, "setpoints / constraints", fontSize=9))
    drawing.add(String(285, 163, "observed SOC / currents / voltage", fontSize=9))
    drawing.add(
        String(
            25,
            48,
            "One native context per scenario; sequential timesteps. No physical SOC in DERMS.",
            fontSize=9,
        )
    )
    drawing.add(
        String(
            25,
            31,
            "SAIDI / SAIFI: posterior annual estimates, never MILP objective terms.",
            fontSize=9,
        )
    )
    return drawing


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--motor", type=Path, required=True)
    parser.add_argument("--annual", type=Path, required=True)
    parser.add_argument("--controlled", type=Path, required=True)
    parser.add_argument(
        "--output", type=Path, default=ROOT / "docs/publication/EVIDENCE_FOR_DIGEST"
    )
    args = parser.parse_args()
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    annual = json.loads(args.annual.read_text(encoding="utf8"))
    controlled = json.loads(args.controlled.read_text(encoding="utf8"))
    (out / "canonical_annual_results.json").write_text(
        json.dumps(annual, separators=(",", ":")), encoding="utf8"
    )
    (out / "canonical_controlled_results.json").write_text(
        json.dumps(controlled, separators=(",", ":")), encoding="utf8"
    )
    rows = []
    for s in annual["scenarios"]:
        zone = s["reliability"]["zone"]
        rows.append(
            {
                "comparison_group": "ANNUAL_PUBLIC_CASE",
                "scenario": s["scenario"],
                "hours": s["duration_hours"],
                "step_minutes": 60,
                "J": "NOT_EVALUATED",
                "J_unit": "dimensionless",
                "SAIDI": zone["saidi_hours_per_customer_year"],
                "SAIDI_unit": "h/customer/year",
                "SAIFI": zone["saifi_interruptions_per_customer_year"],
                "SAIFI_unit": "interruptions/customer/year",
                "reliability_horizon": "annual",
                "overload_asset_hours": sum(a["overload_hours"] for a in s["assets"]),
                "physical_status": s["operational_status"],
                "validity": "ASSUMED_EQ4_SENSITIVITY_NOT_CALIBRATED",
            }
        )
    best = []
    for control, info in controlled["controls"].items():
        candidate = next(
            c for c in controlled["candidates"] if c["candidate_id"] == info["best_candidate_id"]
        )
        best.append(candidate)
        zone = candidate["native"]["reliability"]["zone"]
        rows.append(
            {
                "comparison_group": "CONTROLLED_24H_B0_B1_B2",
                "scenario": candidate["candidate_id"],
                "hours": candidate["native"]["duration_hours"],
                "step_minutes": candidate["steps"][0]["duration_hours"] * 60,
                "J": candidate["assessment"]["objective"],
                "J_unit": "dimensionless",
                "SAIDI": zone["saidi_hours_per_customer_year"],
                "SAIDI_unit": "h/customer/year",
                "SAIFI": zone["saifi_interruptions_per_customer_year"],
                "SAIFI_unit": "interruptions/customer/year",
                "reliability_horizon": "annual_base_rates_only",
                "overload_asset_hours": sum(
                    a["overload_hours"] for a in candidate["native"]["assets"]
                ),
                "physical_status": candidate["assessment"]["status"],
                "validity": "PUBLIC_TEST_FEEDER_WITH_ASSUMPTIONS",
            }
        )
    with (out / "results_summary.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    with (out / "paper_reference_only.csv").open("w", newline="", encoding="utf8") as f:
        writer = csv.writer(f)
        writer.writerow(["scenario", "SAIFI", "SAIDI", "validity", "source_locator"])
        writer.writerows(
            [
                [n, saifi, saidi, "PAPER_REFERENCE_NOT_REPLICATED", "manuscript p4 Table II"]
                for n, saifi, saidi in [
                    ("Baseline", 0.2066, 2.00474),
                    ("OL data added", 0.2203, 2.13758),
                    ("Residential BESS", 0.21666, 2.10159),
                    ("Utility BESS", 0.21426, 2.07832),
                ]
            ]
        )
    with (args.motor / "data/research/ieee13/annual_profile.csv").open(encoding="utf8") as profile:
        start = datetime.fromisoformat(next(csv.DictReader(profile))["timestamp"])
    stress_series = []
    for scenario in annual["scenarios"]:
        points = [
            (
                (
                    datetime.fromisoformat(row["timestamp"].replace("Z", "+00:00")) - start
                ).total_seconds()
                / 86400,
                sum(a["overload_hours"] or 0 for a in row["assets"]),
            )
            for row in scenario["samples"]
        ]
        stress_series.append((scenario["scenario"], points))
    stress = chart(
        "Native cumulative overload exposure, 8760 hourly intervals",
        stress_series,
        "Days since " + start.date().isoformat(),
        "asset-hours",
    )
    chosen = best[-1]
    storage = chosen["steps"][0]["storage"]
    soc_series = []
    for resource in storage:
        points = [
            (
                row["simulated_hour"],
                next(
                    s["soc_after_percent"]
                    for s in row["storage"]
                    if s["asset_id"] == resource["asset_id"]
                ),
            )
            for row in chosen["steps"]
        ]
        soc_series.append((resource["asset_id"].split(".")[-1], points))
    soc = chart(
        "Observed native Storage SOC: " + chosen["candidate_id"],
        soc_series,
        "Hours from " + chosen["steps"][0]["interval_start_local"],
        "SOC (%)",
    )
    comparison = chart(
        "Best evaluated feasible portfolios: same 24 h physics",
        [("J operational", [(i, c["assessment"]["objective"]) for i, c in enumerate(best)])],
        "Controlled TKG use (not global optimality)",
        "dimensionless J",
        xlabels=[c["control"] for c in best],
    )
    comparison.add(
        String(
            150,
            255,
            "; ".join(f"{c['control']}: {c['assessment']['objective']:.6f}" for c in best),
            fontSize=8,
        )
    )
    drawings = {
        "figure_architecture": architecture(),
        "figure_temporal_stress": stress,
        "figure_storage_soc": soc,
        "figure_scenario_comparison": comparison,
    }
    for name, drawing in drawings.items():
        renderSVG.drawToFile(drawing, str(out / (name + ".svg")))
    canvas = Canvas(str(out / "evidence_figures.pdf"), pagesize=(612, 430))
    for drawing in drawings.values():
        renderPDF.draw(drawing, canvas, 40, 65)
        canvas.showPage()
    canvas.save()
    source = args.motor / "docs/research/source_parameters.json"
    shutil.copyfile(source, out / "source_parameters.json")
    shutil.copyfile(args.motor / "docs/research/01_SOURCE_AUDIT.md", out / "01_SOURCE_AUDIT.md")
    if (args.motor / "docs/research/evidence/sensitivity_summary.json").exists():
        shutil.copyfile(
            args.motor / "docs/research/evidence/sensitivity_summary.json",
            out / "sensitivity_summary.json",
        )
    paths = [
        p
        for folder in (
            args.motor / "packages",
            args.motor / "data/research",
            ROOT / "backend",
            ROOT / "frontend/src",
            ROOT / "scripts",
        )
        for p in folder.rglob("*")
        if p.is_file()
        and p.suffix.lower() in {".py", ".js", ".dss", ".csv", ".json"}
        and "__pycache__" not in p.parts
    ]
    manifest = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "code_commits": {"motor": commit(args.motor), "derms": commit(ROOT)},
        "source_file_sha256": {
            str(p.relative_to(args.motor))
            if p.is_relative_to(args.motor)
            else "DERMS/" + str(p.relative_to(ROOT)): digest(p)
            for p in paths
        },
        "canonical_input_sha256": {
            "annual": digest(args.annual),
            "controlled": digest(args.controlled),
        },
        "python": sys.version,
        "platform": platform.platform(),
        "logical_cpu_count": os.cpu_count(),
        "engine_version": annual["scenarios"][0]["engine_version"],
        "scientific_sources": [
            {
                "title": "Integrating DERMS Operational Data into Distribution System Reliability Assessment",
                "status": "USER_PROVIDED_PUBLICATION_UNCONFIRMED",
                "sha256": "478fc3fcd4d35ce66163d88469d3c3a9f64281759212345cc2352478cb87ccf3",
                "parameters": "source_parameters.json",
            },
            {"doi": "10.3390/en19081982", "scope": "cloud architecture and performance only"},
            {
                "url": "https://standards.ieee.org/ieee/C57.91/7163/",
                "version": "C57.91-2025",
                "access": "METADATA_ONLY",
            },
            {
                "url": "https://opendss.epri.com/DoReliabilityCalc.html",
                "scope": "native annual indices",
            },
        ],
        "execution_configuration": {
            "annual": {
                "hours": 8760,
                "step_minutes": 60,
                "year": 2025,
                "timezone": "UTC-05 fixed",
                "profile": "analytic_assumed",
            },
            "controlled": controlled.get("request", "NOT_PROVIDED"),
            "native_year_performance": "three serial runs; process CPU/RSS not isolated per concurrent job",
            "http_summary": "http_summary.json",
        },
        "random_seed": "NONE_DETERMINISTIC",
        "model_manifest": json.loads(
            (args.motor / "data/research/ieee13/manifest.json").read_text(encoding="utf8")
        ),
        "native_annual_intervals": sum(s["total_steps"] for s in annual["scenarios"]),
        "controlled_candidates": len(controlled["candidates"]),
        "controlled_completed_intervals": sum(len(c["steps"]) for c in controlled["candidates"]),
        "verification": json.loads((out / "verification_results.json").read_text(encoding="utf8"))
        if (out / "verification_results.json").exists()
        else {"status": "NOT_PROVIDED"},
        "annual_process_metrics": [
            {
                key: row[key]
                for key in (
                    "scenario",
                    "wall_seconds",
                    "process_cpu_seconds",
                    "peak_process_rss_mb",
                )
            }
            for row in annual["scenarios"]
        ],
        "ollama_real": "NOT_RUN",
        "aws": "NOT_RUN",
        "paper_replication": "PAPER_REFERENCE_NOT_REPLICATED",
        "scope": "PUBLIC_TEST_FEEDER_WITH_ASSUMPTIONS; equations under explicit dimensional assumptions",
        "artifact_sha256": {
            p.name: digest(p)
            for p in out.iterdir()
            if p.is_file() and p.name != "reproduction_manifest.json"
        },
    }
    (out / "reproduction_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf8")
    with ZipFile(out.parent / "IASAM2027_evidence.zip", "w", ZIP_DEFLATED) as archive:
        for path in sorted(out.iterdir()):
            if path.is_file():
                archive.write(path, path.name)
    print(f"Generated {len(drawings)} SVG figures, PDF, CSV and manifest in {out}")


if __name__ == "__main__":
    main()
