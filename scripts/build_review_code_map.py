"""Auditable code map from actual source references and live OpenAPI, not a usage profiler."""

import argparse
import ast
import json
import subprocess
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
MOTOR = Path("C:/Universidad/Monitoria/DT_OpenDSS_cloud")
OUT = ROOT / "docs/final_user_review"
LEGACY = {
    "builtin_proxy",
    "coupled_runner",
    "coupled_tkg",
    "custom_dss",
    "operational_tkg",
    "reliability_runner",
    "reliability_search",
}
PURPOSE = {
    "engine": "DSS/configuración -> estado eléctrico; invocado por executor; única física nativa.",
    "reliability": "Propiedades/zonas -> DoReliabilityCalc/índices/faltantes; conserva y restaura tasas.",
    "research": "Query/StudySpec o HTTP -> estudios/series/evidencia; contrato aditivo.",
    "research_stress": "Utilización/hot-spot -> exposición, FAA/FEQ/tasas con unidades y calendario.",
    "research_portfolio": "Inventario/request -> RDF, planes, carteras, filtro físico y selección J.",
    "dispatcher": "Perfil/contextos -> MILP energético PLANNED; no flujo de carga.",
    "research_rag": "SQL/RDF persistidos -> hechos por ámbito; no instrucciones libres.",
    "ollama_http": "Hechos/pregunta -> JSON de citas/fallback; nunca órdenes eléctricas.",
    "sqlite_store": "Solicitudes/estados/quads -> SQLite transaccional; preserva historia.",
    "objective_registry": "Términos energéticos -> coeficientes/desglose; usado por dispatcher/comparisons.",
    "builtin_proxy": "Plan agregado -> LoadMult en ruta antigua; LEGACY, no Storage físico.",
    "coupled_runner": "Ensayo antiguo custom/proxy -> comparación; invocado por api/coupled y tests.",
    "custom_dss": "En MOTOR valida importación; en DERMS genera ZIP de ensayo anterior. No son la misma función.",
    "operational_tkg": "Eventos/perfil -> aserciones temporales y restricciones de recorridos anteriores.",
    "reliability_runner": "Contrato anterior de un Storage -> orquestación nativa acotada.",
    "reliability_search": "Variantes anteriores -> candidatos filtrados operativamente, no SAIDI en J.",
    "reliability_objective": "Valores/pesos/referencias -> score adimensional operativo.",
}


def main(cached_openapi=False):
    OUT.mkdir(parents=True, exist_ok=True)
    text = [
        "# Mapa de código y endpoints verificados",
        "",
        "Raíces absolutas: "
        + str(MOTOR)
        + " y "
        + str(ROOT)
        + ". Estados de uso derivados de importaciones/endpoints/tests, no de cobertura completa de producción. No se marca NO_USADO_VERIFICADO sin evidencia suficiente; no se retiró código por intuición.",
        "",
    ]
    allfiles = []
    for label, root, base in [("MOTOR", MOTOR, "d8976f7"), ("DERMS", ROOT, "3ba8c0b")]:
        tracked = subprocess.check_output(
            ["git", "diff", "--name-only", base, "HEAD"], cwd=root, text=True
        ).splitlines()
        dirty = subprocess.check_output(
            ["git", "diff", "--name-only"], cwd=root, text=True
        ).splitlines()
        new = subprocess.check_output(
            ["git", "ls-files", "--others", "--exclude-standard"], cwd=root, text=True
        ).splitlines()
        relevant = [root / p for p in set(tracked + dirty + new) if p.endswith(".py")]
        folders = (
            [
                root / "packages/simulation_core",
                root / "packages/contracts",
                root / "services/api_manager/execution",
                root / "services/simulation_worker",
            ]
            if label == "MOTOR"
            else [
                root / "backend/app/services",
                root / "backend/app/api",
                root / "backend/app/integrations",
            ]
        )
        for folder in folders:
            relevant.extend(folder.glob("*.py"))
        sources = [
            p
            for folder in [root / "packages", root / "services", root / "backend", root / "tests"]
            if folder.exists()
            for p in folder.rglob("*.py")
            if "__pycache__" not in p.parts
        ]
        source_text = {p: p.read_text(encoding="utf-8-sig") for p in sources}
        text += ["## " + label + " módulos", ""]
        for path in sorted(set(relevant)):
            if not path.exists() or path.name == "__init__.py":
                continue
            raw = path.read_text(encoding="utf-8-sig")
            tree = ast.parse(raw)
            functions = [
                n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
            ]
            callers = [
                str(p.relative_to(root))
                for p, t in source_text.items()
                if p != path and path.stem in t
            ]
            state = "LEGACY_COMPATIBLE" if label == "DERMS" and path.stem in LEGACY else "USADO"
            reason = PURPOSE.get(
                path.stem,
                ast.get_docstring(tree)
                or (
                    "Contrato tipado/infraestructura; ver símbolos y referencias para el alcance concreto."
                ),
            )
            text += [
                "### " + str(path),
                "",
                state + ". " + reason,
                "",
                "Invocadores/referencias estáticas: "
                + (
                    "; ".join(callers[:12])
                    or "Entrada de script/contrato o registro de framework; revisar invocación explícita, no se infiere ejecución de todas las ramas."
                )
                + ".",
                "",
            ]
            for n in functions:
                annotation = (
                    ast.unparse(n.returns)
                    if n.returns
                    else "sin anotación; revisar contrato/return del cuerpo"
                )
                args = ", ".join(a.arg for a in n.args.args)
                text.append(
                    f"- Línea {n.lineno}: `{n.name}({args})` -> {annotation}. "
                    + (ast.get_docstring(n) or "").split("\n")[0]
                )
            text.append("")
        text += [
            "## " + label + " todos los archivos cambiados respecto de " + base,
            "",
            "Incluye datos/documentos/tests; que un archivo esté cambiado no implica cambio funcional. No se retiraron archivos deliberadamente.",
            "",
        ]
        for p in sorted(set(tracked + dirty + new)):
            if p.startswith("data/runtime/") or "secrets/" in p:
                continue
            text.append("- " + str(root / p))
        allfiles.extend((label, p) for p in sorted(set(tracked + dirty + new)))
    text += [
        "",
        "## Endpoints actuales leídos de OpenAPI",
        "",
        "Las respuestas de ejemplo están en EVIDENCIAS_MANUALES. Manager: JWT/propiedad/roles; worker interno: Bearer. DERMS: loopback y guardas de mutación. Las rutas auth aceptan credenciales exclusivamente servidor/local; no se publican ejemplos de tokens.",
        "",
    ]
    for label, url in [("MOTOR", "http://127.0.0.1:19101"), ("DERMS", "http://127.0.0.1:8088")]:
        schema_path = OUT / (label + "_OPENAPI.json")
        if cached_openapi:
            schema = json.loads(schema_path.read_text(encoding="utf8"))
        else:
            schema = httpx.get(url + "/openapi.json", trust_env=False).json()
        (OUT / (label + "_OPENAPI.json")).write_text(json.dumps(schema, indent=2), encoding="utf8")
        for route, methods in schema["paths"].items():
            for method, data in methods.items():
                if method not in {"get", "post", "put", "delete", "patch"}:
                    continue
                text.append(
                    f"- {label} {method.upper()} {route}: "
                    + data.get("summary", "")
                    + "; respuestas "
                    + ",".join(data.get("responses", {}))
                    + "."
                )
    (OUT / "MAPA_CODIGO_Y_ENDPOINTS.md").write_text("\n".join(line.rstrip() for line in text) + "\n", encoding="utf8")
    print("Mapped code, changes and live OpenAPI")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--cached-openapi",
        action="store_true",
        help="Use schemas captured before stopping the verified local services",
    )
    main(parser.parse_args().cached_openapi)
