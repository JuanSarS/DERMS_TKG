import { request } from "../api.js";

export async function reliabilityPage(root) {
  root.innerHTML = `<section class="card"><h1>Confiabilidad experimental</h1>
    <p>Se presenta el mejor candidato evaluado, no un óptimo global.</p>
    <label for="searchId">Identificador de búsqueda</label>
    <input id="searchId" autocomplete="off"><button id="loadSearch">Consultar</button>
    <div id="searchResult" aria-live="polite"></div></section>`;
  const output = root.querySelector("#searchResult");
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
            `Intervalo ${step.interval_start_local ?? "NO_DATA"} — ${step.interval_end_utc ?? "NO_DATA"}; duración ${step.duration_hours ?? "NO_DATA"} h; tensión ${step.min_voltage_pu ?? "NO_DATA"}–${step.max_voltage_pu ?? "NO_DATA"} pu; Storage ${command.observed_kw ?? "NO_DATA"} kW; SOC ${command.soc_percent ?? "NO_DATA"} %`,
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
      output.replaceChildren(pre);
    } catch (error) {
      output.textContent = error.message;
    }
  };
}
