import cytoscape from "cytoscape";
import { request } from "../api.js";
import { drawSeries } from "../components/charts.js";

function download(name, content, type) {
  const link = document.createElement("a");
  const url = URL.createObjectURL(new Blob([content], { type }));
  link.href = url;
  link.download = name;
  link.click();
  URL.revokeObjectURL(url);
}

export async function studyPage(root) {
  root.innerHTML = `<section class="card"><h1>Estudio DERMS multirrecurso</h1>
    <p>OpenDSS verifica estados fisicos y confiabilidad. B0/B1/B2 compara restricciones sobre la misma red.</p>
    <p>El caso IEEE13 research contiene supuestos experimentales; no reproduce el alimentador del articulo.</p>
    <pre id="engineSource">Comprobando origen configurado...</pre><form id="studyForm"><label for="case">Circuito</label><select id="case"><option value="research_ieee13">IEEE13 research — supuestos explicitos</option></select>
    <button type="button" id="preflight">Validar e inventariar</button>
    <label for="modelZip">Importar modelo DSS/ZIP (permiso administrador del motor)</label><input type="file" id="modelZip" accept=".zip,.dss">
    <button type="button" id="uploadModel">Importar al catalogo</button>
    <label for="studyStart">Inicio ISO 8601 con zona horaria</label><input id="studyStart" style="width:100%;max-width:32rem" value="2025-01-01T00:00:00-05:00" required>
    <label for="hours">Horizonte (horas)</label><input type="number" id="hours" value="24" min="1" max="168" required>
    <label for="minutes">Resolucion (minutos)</label><input type="number" id="minutes" value="30" min="1" max="60" required>
    <label for="loadFactor">Multiplicador de demanda (supuesto)</label><input type="number" id="loadFactor" value="0.6" step="0.01" min="0.01" required>
    <label for="vmax">Limite superior de tension (pu, supuesto de estudio)</label><input type="number" id="vmax" value="1.06" step="0.01" required>
    <label for="criticalAsset">Activo critico verificado por motor</label><select id="criticalAsset"><option>Transformer.xfm1</option></select>
    <label for="restrictedResource">Recurso no disponible en B2</label><select id="restrictedResource"><option value="Storage.area_b">Storage.area_b</option></select>
    <label for="fromHour">No disponible desde hora local</label><input id="fromHour" type="number" min="0" max="23" value="17">
    <label for="toHour">Hasta hora local</label><input id="toHour" type="number" min="1" max="24" value="20">
    <label for="controlsMode">Comparacion</label><select id="controlsMode"><option value="B0">B0 primero</option><option value="all">B0 / B1 / B2</option></select><button type="submit">Ejecutar seleccion</button></form>
    <p id="studyMessage" aria-live="polite">Valide el circuito antes de ejecutar. Las restricciones se guardan y consultan en RDF.</p>
    <pre id="caseSummary"></pre><div id="network" style="height:340px"></div>
    <details><summary>Configuracion JSON avanzada</summary><textarea id="advancedStudy" rows="5" placeholder="Opcional: campos de PortfolioRequest"></textarea></details>
    <label for="studyId">Consultar estudio guardado</label><input id="studyId"><button id="readStudy">Consultar</button>
    <details><summary>Consultar job nativo existente, sin reenviar comandos</summary><label for="nativeSession">Session ID motor</label><input id="nativeSession"><label for="nativeJob">Job ID motor</label><input id="nativeJob"><button type="button" id="inspectNative">Consultar job existente</button><pre id="nativeOutput"></pre></details><button type="button" id="inspectKnowledge">Consultar TKG: recurso y ventana</button><pre id="knowledgeOutput"></pre>
    <label for="explainCandidate">Candidato para explicar</label><select id="explainCandidate"></select>
    <label for="explainQuestion">Pregunta a Ollama (solo hechos citados)</label><input id="explainQuestion" value="Cita J, SAIDI y SAIFI con unidades y sin afirmar optimo global.">
    <button type="button" id="explainStudy">Explicar evidencia con Ollama</button><pre id="explainOutput"></pre>
    <div id="studyOutput"></div></section>`;
  let inventory = null;
  let network = null;
  const message = root.querySelector("#studyMessage");
  const output = root.querySelector("#studyOutput");
  const byId = (id) => root.querySelector(`#${id}`);
  const fill = (element, items, label, value) => {
    element.replaceChildren();
    for (const item of items) {
      const option = document.createElement("option");
      option.textContent = label(item);
      option.value = value(item);
      element.append(option);
    }
  };
  try {
    const connection = await request("/research/v1/connection");
    byId("engineSource").textContent = JSON.stringify(connection, null, 2);
    if (connection.state === "BLOCKED_REMOTE_DESTINATION")
      throw new Error("Destino bloqueado: configure el opt-in exclusivamente en backend");
    const models = await request("/research/v1/cases");
    fill(
      byId("case"),
      models,
      (m) => m.name,
      (m) => m.id,
    );
    byId("case").value = "research_ieee13";
  } catch (error) {
    message.textContent = error.message;
  }
  byId("preflight").onclick = async () => {
    try {
      inventory = await request("/research/v1/preflight", "POST", { case: byId("case").value });
      byId("caseSummary").textContent = JSON.stringify(
        {
          status: inventory.status,
          customers: inventory.customers,
          loads: inventory.loads,
          hash: inventory.model_fingerprint,
          engine: inventory.engine_version,
          missing: inventory.missing,
          protections: inventory.protection,
          reliability: inventory.zone_validation,
          source: "Native OpenDSS inventory; research assumptions",
        },
        null,
        2,
      );
      fill(
        byId("criticalAsset"),
        [...inventory.transformers, ...inventory.lines],
        (a) => a.element,
        (a) => a.element,
      );
      if (inventory.transformers.some((a) => a.element.toLowerCase() === "transformer.xfm1"))
        byId("criticalAsset").value = inventory.transformers.find(
          (a) => a.element.toLowerCase() === "transformer.xfm1",
        ).element;
      fill(
        byId("restrictedResource"),
        inventory.storage,
        (a) => `${a.element}: ${a.soc_kwh} kWh / ${a.rated_kw} kW`,
        (a) => a.element,
      );
      if (inventory.storage.some((a) => a.element.toLowerCase() === "storage.area_b"))
        byId("restrictedResource").value = inventory.storage.find(
          (a) => a.element.toLowerCase() === "storage.area_b",
        ).element;
      const nodes = new Set(inventory.branches.flatMap((b) => [b.bus_from, b.bus_to]));
      network = cytoscape({
        container: byId("network"),
        elements: [
          ...[...nodes].map((id) => ({ data: { id } })),
          ...inventory.branches.map((b, i) => ({
            data: {
              id: `edge-${i}`,
              source: b.bus_from,
              target: b.bus_to,
              label: b.element,
              element: b.element,
            },
          })),
        ],
        style: [
          {
            selector: "node",
            style: { label: "data(id)", "background-color": "#44bde8", color: "#dddddd" },
          },
          {
            selector: "edge",
            style: {
              label: "data(label)",
              "font-size": 9,
              "line-color": "#6896aa",
              color: "#dddddd",
              "curve-style": "bezier",
            },
          },
        ],
        layout: { name: "breadthfirst" },
      });
      message.textContent =
        inventory.status === "READY"
          ? "Preflight listo. Inventario y conectividad provienen del motor."
          : "Faltan datos: revise el inventario antes de ejecutar.";
    } catch (error) {
      message.textContent = error.message;
    }
  };
  byId("uploadModel").onclick = async () => {
    const file = byId("modelZip").files[0];
    if (!file) {
      message.textContent = "Seleccione un archivo.";
      return;
    }
    const body = new FormData();
    body.append("file", file);
    try {
      const response = await fetch("/api/research/v1/import-model", { method: "POST", body });
      if (!response.ok) throw new Error(`Importacion rechazada: HTTP ${response.status}`);
      const meta = await response.json();
      const masters = meta.recommended_masters ?? meta.masters ?? [];
      for (const master of masters) {
        const option = document.createElement("option");
        option.value = `custom:${meta.model_id}:${master}`;
        option.textContent = `${meta.name ?? meta.model_id}: ${master}`;
        byId("case").append(option);
      }
      if (masters.length) byId("case").value = `custom:${meta.model_id}:${masters[0]}`;
      inventory = null;
      message.textContent =
        "Modelo importado por el validador del motor. Seleccione master y valide.";
    } catch (error) {
      message.textContent = error.message;
    }
  };
  byId("inspectNative").onclick = async () => {
    try {
      const data = await request(
        `/research/v1/native-jobs/${encodeURIComponent(byId("nativeSession").value)}/${encodeURIComponent(byId("nativeJob").value)}`,
      );
      byId("nativeOutput").textContent = JSON.stringify(data, null, 2);
    } catch (error) {
      byId("nativeOutput").textContent =
        `${error.message}. No se crea otra sesion ni se reenvia el comando.`;
    }
  };
  byId("inspectKnowledge").onclick = async () => {
    try {
      const id = byId("studyId").value;
      const start = new Date(Date.parse(byId("studyStart").value)).toISOString();
      const end = new Date(Date.parse(start) + Number(byId("hours").value) * 3600000).toISOString();
      const data = await request(
        `/research/v1/portfolios/${encodeURIComponent(id)}/evidence?asset_id=${encodeURIComponent(byId("restrictedResource").value)}&start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`,
      );
      byId("knowledgeOutput").textContent = JSON.stringify(data, null, 2);
    } catch (error) {
      byId("knowledgeOutput").textContent = error.message;
    }
  };
  function render(result) {
    fill(
      byId("explainCandidate"),
      result.candidates ?? [],
      (c) => c.candidate_id,
      (c) => c.candidate_id,
    );
    byId("explainCandidate").value =
      result.controls?.B2?.best_candidate_id ?? result.candidates?.[0]?.candidate_id ?? "";
    if (network) {
      const selected =
        result.candidates.find((c) => c.candidate_id === result.controls?.B2?.best_candidate_id) ??
        result.candidates[0];
      network.edges().forEach((edge) => {
        const element = edge.data("element") ?? edge.data("label");
        const states = (selected?.steps ?? [])
          .flatMap((s) => s.assets)
          .filter((a) => a.asset_id.toLowerCase() === element.toLowerCase());
        if (element.toLowerCase() === (result.critical_asset ?? "").toLowerCase())
          edge.style({ "line-color": "#f6ae2d", width: 4 });
        if (states.some((a) => a.utilization > 1))
          edge.style({ "line-color": "#e75c66", width: 5 });
      });
    }
    output.replaceChildren();
    const summary = document.createElement("pre");
    summary.textContent = JSON.stringify(
      {
        status: result.status,
        source: result.source ?? "HISTORICAL_NO_ORIGIN",
        run_id: result.request_id,
        session_id: result.session_id,
        model_fingerprint: result.model_fingerprint,
        engine_version: result.engine_version,
        start: result.request?.start,
        step_minutes: result.request?.step_minutes,
        rates: "ASSUMED / NOT_CALIBRATED; SAIDI and SAIFI annual",
        controls: result.controls,
        validity: result.validity,
        wall_seconds: result.wall_seconds,
      },
      null,
      2,
    );
    output.append(summary);
    const csv = [
      [
        "candidate",
        "control",
        "status",
        "J",
        "SAIDI_h_customer_year",
        "SAIFI_interruptions_customer_year",
      ],
    ];
    for (const candidate of result.candidates ?? []) {
      const zone = candidate.native?.reliability?.zone;
      csv.push([
        candidate.candidate_id,
        candidate.control,
        candidate.assessment.status,
        candidate.assessment.objective ?? "",
        zone?.saidi_hours_per_customer_year ?? "",
        zone?.saifi_interruptions_per_customer_year ?? "",
      ]);
      const text = document.createElement("p");
      text.textContent = `${candidate.candidate_id}: ${candidate.assessment.status}; job_id=${candidate.job_id}; J=${candidate.assessment.objective ?? "NO_DATA"}; SAIDI=${zone?.saidi_hours_per_customer_year ?? "NOT_EVALUATED"} h/(cliente ano); SAIFI=${zone?.saifi_interruptions_per_customer_year ?? "NOT_EVALUATED"} interrupciones/(cliente ano)`;
      output.append(text);
      if (result.controls?.[candidate.control]?.best_candidate_id !== candidate.candidate_id)
        continue;
      const rows = (candidate.steps ?? []).map((step) => ({
        timestamp: step.interval_end_utc,
        loss: step.loss_kw,
        min_v: step.min_voltage_pu,
        max_v: step.max_voltage_pu,
        target_u: step.assets.find(
          (a) => a.asset_id.toLowerCase() === (result.critical_asset ?? "").toLowerCase(),
        )?.utilization,
        target_a: Math.max(
          ...(step.assets.find(
            (a) => a.asset_id.toLowerCase() === (result.critical_asset ?? "").toLowerCase(),
          )?.currents_a ?? [0]),
        ),
        target_kw: step.assets.find(
          (a) => a.asset_id.toLowerCase() === (result.critical_asset ?? "").toLowerCase(),
        )?.power_kw,
        target_ol_h: step.assets.find(
          (a) => a.asset_id.toLowerCase() === (result.critical_asset ?? "").toLowerCase(),
        )?.overload_hours,
        ...Object.fromEntries(
          (step.storage ?? []).flatMap((s) => [
            [`${s.asset_id}_kwh`, s.soc_after_kwh],
            [`${s.asset_id}_percent`, s.soc_after_percent],
            [`${s.asset_id}_kw`, s.observed_kw],
          ]),
        ),
      }));
      const fields = [
        ...[...(candidate.steps?.[0]?.storage ?? [])].flatMap((s) => [
          [`${s.asset_id}_kwh`, `${s.asset_id} SOC observado kWh`],
          [`${s.asset_id}_percent`, `${s.asset_id} SOC %`],
          [`${s.asset_id}_kw`, `${s.asset_id} kW observado`],
        ]),
        ["target_u", "Utilizacion activo critico pu"],
        ["target_a", "Corriente maxima activo critico A"],
        ["target_kw", "Potencia activo critico kW"],
        ["target_ol_h", "Sobrecarga acumulada activo critico h"],
        ["loss", "Perdidas kW"],
        ["min_v", "Tension minima pu"],
        ["max_v", "Tension maxima pu"],
      ];
      for (const [key, label] of fields) {
        const box = document.createElement("div");
        box.className = "chart-zone";
        const canvas = document.createElement("canvas");
        canvas.id = `study-${candidate.candidate_id}-${key}`;
        box.append(canvas);
        output.append(box);
        drawSeries(canvas, rows, `${candidate.candidate_id}: ${label}`, [{ key, label }], {
          labelKey: "timestamp",
        });
      }
    }
    const jsonButton = document.createElement("button");
    jsonButton.textContent = "Exportar JSON con evidencia";
    jsonButton.onclick = () =>
      download("research-results.json", JSON.stringify(result, null, 2), "application/json");
    output.prepend(jsonButton);
    const csvButton = document.createElement("button");
    csvButton.textContent = "Exportar resumen CSV";
    csvButton.onclick = () =>
      download(
        "research-summary.csv",
        csv.map((r) => r.map((v) => `"${String(v).replaceAll('"', '""')}"`).join(",")).join("\n"),
        "text/csv",
      );
    output.prepend(csvButton);
    const pngButton = document.createElement("button");
    pngButton.textContent = "Exportar primer grafico PNG";
    pngButton.onclick = () => {
      const canvas = output.querySelector("canvas");
      if (canvas) {
        const a = document.createElement("a");
        a.href = canvas.toDataURL("image/png");
        a.download = "observed-soc.png";
        a.click();
      }
    };
    output.prepend(pngButton);
  }
  byId("explainStudy").onclick = async () => {
    byId("explainOutput").textContent = "Consultando evidencia persistida y modelo local...";
    try {
      const params = new URLSearchParams({
        candidate_id: byId("explainCandidate").value,
        question: byId("explainQuestion").value,
      });
      const answer = await request(
        `/research/v1/portfolios/${encodeURIComponent(byId("studyId").value)}/explain?${params}`,
        "POST",
      );
      byId("explainOutput").textContent = JSON.stringify(answer.explanation, null, 2);
    } catch (error) {
      byId("explainOutput").textContent = error.message;
    }
  };
  byId("studyForm").onsubmit = async (event) => {
    event.preventDefault();
    if (inventory?.status !== "READY") {
      message.textContent = "Valide el modelo seleccionado primero.";
      return;
    }
    const button = event.target.querySelector('button[type="submit"]');
    button.disabled = true;
    let launched = false;
    try {
      const start = byId("studyStart").value;
      if (!/(Z|[+-]\d{2}:\d{2})$/.test(start)) throw new Error("El inicio requiere zona horaria.");
      const from = Number(byId("fromHour").value);
      const to = Number(byId("toHour").value);
      if (to <= from) throw new Error("Intervalo de disponibilidad invalido.");
      const requestId = crypto.randomUUID();
      byId("studyId").value = requestId;
      const payload = {
        request_id: requestId,
        case: byId("case").value,
        start,
        hours: Number(byId("hours").value),
        step_minutes: Number(byId("minutes").value),
        load_multiplier: Number(byId("loadFactor").value),
        voltage_max_pu: Number(byId("vmax").value),
        critical_asset: byId("criticalAsset").value,
        timeout_seconds: 900,
        controls: byId("controlsMode").value === "B0" ? ["B0"] : ["B0", "B1", "B2"],
        static_unavailable: inventory.storage
          .filter((s) => s.element.toLowerCase() === "storage.central")
          .map((s) => s.element),
        events: [
          {
            element: byId("restrictedResource").value,
            start: new Date(Date.parse(start) + from * 3600000).toISOString(),
            end: new Date(Date.parse(start) + to * 3600000).toISOString(),
            available: false,
          },
        ],
        ...(byId("advancedStudy").value.trim() ? JSON.parse(byId("advancedStudy").value) : {}),
      };
      message.textContent = `Estudio ${requestId} en ejecucion; no repita comandos ante perdida de comunicacion.`;
      launched = true;
      output.replaceChildren();
      byId("explainCandidate").replaceChildren();
      byId("explainOutput").textContent = "";
      byId("knowledgeOutput").textContent = "";
      await request("/research/v1/portfolio-jobs", "POST", payload);
      const deadline = Date.now() + 920000;
      while (true) {
        await new Promise((resolve) => setTimeout(resolve, 3000));
        const progress = await request(`/research/v1/portfolio-jobs/${requestId}`);
        const last = progress.events?.at(-1);
        message.textContent = `${requestId}: ${progress.status}; ${last?.stage ?? "QUEUED"}; ${JSON.stringify(last?.data ?? {})}`;
        if (progress.result_available) break;
        if (Date.now() > deadline)
          throw new Error("Tiempo de seguimiento agotado; consulte el mismo ID");
      }
      const record = await request(`/research/v1/portfolios/${requestId}`);
      render(record.result);
      launched = record.result.status === "RECONCILIATION_REQUIRED";
      message.textContent = "Comparacion terminada. Los estados fisicos son observados en OpenDSS.";
    } catch (error) {
      message.textContent = `${error.message}. Consulte el ID antes de repetir.`;
    } finally {
      button.disabled = launched;
    }
  };
  byId("readStudy").onclick = async () => {
    try {
      const record = await request(
        `/research/v1/portfolios/${encodeURIComponent(byId("studyId").value)}`,
      );
      const sessionEvent = record.events?.findLast((entry) => entry.data?.session_id);
      const jobEvent = record.events?.findLast((entry) => entry.data?.job_id);
      byId("nativeSession").value = sessionEvent?.data.session_id ?? "";
      byId("nativeJob").value = jobEvent?.data.job_id ?? "";
      if (record.result) {
        render(record.result);
        root.querySelector('button[type="submit"]').disabled =
          record.status === "RECONCILIATION_REQUIRED";
      } else
        message.textContent = `${record.status}; consulte el ID existente, no duplique comandos`;
    } catch (error) {
      message.textContent = error.message;
    }
  };
  byId("case").onchange = () => {
    inventory = null;
    message.textContent = "Valide el nuevo circuito.";
  };
}
