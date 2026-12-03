import { request } from "../api.js";
import { drawSeries } from "../components/charts.js";

export async function reliabilityPage(root) {
  root.innerHTML = `<section class="card"><h1>Confiabilidad experimental</h1>
    <p>Se presenta el mejor candidato evaluado, no un óptimo global.</p>
    <form id="operationalForm">
      <h2>Nueva búsqueda operativa</h2>
      <p>Utilice una sesión local con Storage presente en el modelo. Cada candidato reinicia el circuito.</p>
      <label for="physicalSpec">Escenario y perfiles (JSON)</label>
      <textarea id="physicalSpec" rows="8" required aria-describedby="specHelp"></textarea>
      <p id="specHelp">Incluya session_id, profile, scenario, objective, engine_load_multipliers, storage_element y storage_bus. Las tasas se leen del modelo. Puede cargar una especificación guardada.</p>
      <label for="specFile">Cargar especificación</label><input id="specFile" type="file" accept=".json,application/json">
      <label for="startInstant">Inicio (ISO 8601 con zona horaria)</label>
      <input id="startInstant" style="width:100%;max-width:32rem" placeholder="2026-01-01T00:00:00-05:00" required>
      <label for="resolution">Resolución (minutos)</label><input id="resolution" type="number" min="1" value="30" required>
      <label for="scales">Escalas de despacho (2–5 candidatos)</label><input id="scales" value="0,0.5,1" required>
      <button type="submit">Evaluar candidatos en OpenDSS</button>
    </form>
    <label for="searchId">Identificador de búsqueda</label>
    <input id="searchId" autocomplete="off"><button id="loadSearch">Consultar</button>
    <div id="searchResult" aria-live="polite"></div></section>`;
  const output = root.querySelector("#searchResult");
  root.querySelector("#specFile").onchange = async (event) => {
    const file = event.target.files[0];
    if (file) root.querySelector("#physicalSpec").value = await file.text();
  };
  root.querySelector("#operationalForm").onsubmit = async (event) => {
    event.preventDefault();
    const button = event.target.querySelector("button");
    button.disabled = true;
    try {
      const spec = JSON.parse(root.querySelector("#physicalSpec").value);
      const instant = root.querySelector("#startInstant").value.trim();
      if (!/(Z|[+-]\d{2}:\d{2})$/.test(instant) || !Number.isFinite(Date.parse(instant)))
        throw new Error("El inicio requiere fecha, hora y zona horaria.");
      const minutes = Number(root.querySelector("#resolution").value);
      if (!(minutes >= 1)) throw new Error("Resolución inválida.");
      spec.scenario.step_minutes = minutes;
      spec.profile.records = spec.profile.records.map((row, i) => ({
        ...row,
        timestamp: new Date(Date.parse(instant) + i * minutes * 60000).toISOString(),
      }));
      const scales = root.querySelector("#scales").value.split(",").map(Number);
      if (
        scales.length < 2 ||
        scales.length > 5 ||
        scales.some((v) => !Number.isFinite(v) || v < 0)
      )
        throw new Error("Indique 2–5 escalas finitas no negativas.");
      const terms = ["overload", "utilization", "voltage", "throughput", "losses", "cost"];
      const references = spec.references ?? Object.fromEntries(terms.map((k) => [k, 1]));
      const weights =
        spec.weights ?? Object.fromEntries(terms.map((k) => [k, k === "utilization" ? 1 : 0]));
      const id = crypto.randomUUID();
      root.querySelector("#searchId").value = id;
      output.textContent = `Evaluando ${scales.length} candidatos. Búsqueda ${id}.`;
      await request("/reliability-search", "POST", {
        ...spec,
        request_id: id,
        references,
        weights,
        variants: scales.map((scale) => ({ dispatch_scale: scale })),
      });
      root.querySelector("#loadSearch").click();
    } catch (error) {
      output.textContent = `${error.message} Consulte el identificador antes de enviar otra búsqueda.`;
    } finally {
      button.disabled = false;
    }
  };
  root.querySelector("#loadSearch").onclick = async () => {
    try {
      const id = root.querySelector("#searchId").value.trim();
      const record = await request(`/reliability-search/${encodeURIComponent(id)}`);
      const result = record.result;
      if (!result) {
        output.textContent = `Estado ${record.status}: no hay resultado final. Revise antes de repetir órdenes.`;
        return;
      }
      const lines = [
        `Estado: ${result.status}`,
        `Mejor candidato: ${result.best_candidate_id ?? "NO_DATA"}`,
      ];
      for (const candidate of result.candidates ?? []) {
        const assessment = candidate.assessment ?? {};
        lines.push(`\nCandidato ${candidate.candidate_id}: ${assessment.status ?? "NO_DATA"}`);
        lines.push(
          `J: ${assessment.objective ?? "NO_DATA"}; componentes: ${JSON.stringify(assessment.components ?? {})}`,
        );
        lines.push(`Motivos: ${(assessment.reasons ?? []).join(", ") || "ninguno"}`);
        const report = candidate.report ?? {};
        for (const name of ["baseline", "degraded", "derms"]) {
          const zone = report.scenarios?.[name]?.zone;
          lines.push(
            `${name}: SAIDI ${zone?.saidi_hours_per_customer_year ?? "NO_DATA"} h/(cliente·año); SAIFI ${zone?.saifi_interruptions_per_customer_year ?? "NO_DATA"} interrupciones/(cliente·año)`,
          );
        }
        for (const [index, step] of (report.scenarios?.derms_qsts ?? []).entries()) {
          const command = report.commands?.[index] ?? {};
          lines.push(
            `Intervalo ${step.interval_start_local ?? "NO_DATA"} — ${step.interval_end_utc ?? "NO_DATA"}; duración ${step.duration_hours ?? "NO_DATA"} h; tensión ${step.min_voltage_pu ?? "NO_DATA"}–${step.max_voltage_pu ?? "NO_DATA"} pu; Storage ${command.observed_kw ?? "NO_DATA"} kW; SOC final ${step.storage?.[0]?.soc_after_kwh ?? "NO_DATA"} kWh / ${step.storage?.[0]?.soc_after_percent ?? "NO_DATA"} %`,
          );
          for (const asset of step.assets ?? [])
            lines.push(
              `  ${asset.asset_id}: corriente ${JSON.stringify(asset.currents_a ?? [])} A; utilización ${asset.utilization == null ? "NO_DATA" : `${(asset.utilization * 100).toFixed(1)} %`}; potencia ${asset.power_kw ?? "NO_DATA"} kW`,
            );
        }
        lines.push(
          `Horas sobrecarga: ${report.scenarios?.derms_stress?.overload_hours ?? "NO_DATA"}; evidencia TKG: ${
            (report.tkg_context ?? [])
              .map((x) => x.evidence_uri)
              .filter(Boolean)
              .join(", ") || "NO_DATA"
          }`,
        );
      }
      const pre = document.createElement("pre");
      pre.textContent = lines.join("\n");
      const plots = document.createElement("div");
      output.replaceChildren(pre, plots);
      for (const candidate of result.candidates ?? []) {
        const steps = candidate.report?.scenarios?.derms_qsts ?? [];
        const rows = steps.map((step) => ({
          time: step.interval_end_utc,
          soc_kwh: step.storage?.[0]?.soc_after_kwh,
          soc_percent: step.storage?.[0]?.soc_after_percent,
          overload_h: (step.assets ?? []).some((a) => a.overload_hours != null)
            ? (step.assets ?? []).reduce((sum, a) => sum + (a.overload_hours ?? 0), 0)
            : null,
          line_utilization: Math.max(
            ...(step.assets ?? []).filter((a) => a.asset_type === "Line").map((a) => a.utilization),
          ),
          transformer_utilization: Math.max(
            ...(step.assets ?? [])
              .filter((a) => a.asset_type === "Transformer")
              .map((a) => a.utilization),
          ),
        }));
        for (const row of rows) {
          for (const field of ["line_utilization", "transformer_utilization"])
            if (!Number.isFinite(row[field])) row[field] = null;
        }
        if (!rows.length) continue;
        const definitions = [
          ["soc_kwh", "SOC observado (kWh)"],
          ["overload_h", "Exposición acumulada (horas·activo)"],
          ["soc_percent", "SOC observado (%)"],
          ["line_utilization", "Utilización máxima de líneas (pu)"],
          ["transformer_utilization", "Utilización máxima de transformadores (pu)"],
        ];
        for (const [field, title] of definitions) {
          const box = document.createElement("div");
          box.className = "chart-zone";
          const canvas = document.createElement("canvas");
          canvas.id = `reliability-${candidate.candidate_id}-${field}`;
          box.append(canvas);
          plots.append(box);
          drawSeries(
            canvas,
            rows,
            `${candidate.candidate_id}: ${title}`,
            [{ key: field, label: title }],
            { labelKey: "time" },
          );
        }
      }
    } catch (error) {
      output.textContent = error.message;
    }
  };
}
