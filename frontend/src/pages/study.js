import cytoscape from "cytoscape";
import { request } from "../api.js";
import { clearSeries, drawSeries } from "../components/charts.js";

const SCENARIOS = {
  B0: { title: "Recursos disponibles", color: "#44bde8" },
  B1: { title: "Restricción fija", color: "#efb45e" },
  B2: { title: "Restricciones temporales", color: "#54d6aa" },
};
function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined && text !== null) node.textContent = String(text);
  if (className) node.className = className;
  return node;
}
function number(value, digits = 3) {
  return value !== null && value !== undefined && Number.isFinite(Number(value))
    ? new Intl.NumberFormat("es-CO", { maximumFractionDigits: digits }).format(Number(value))
    : "Sin dato";
}
function metric(label, value, unit = "") {
  const box = el("div", undefined, "metric-tile");
  box.append(
    el("span", label),
    el("strong", typeof value === "number" ? number(value, 6) : (value ?? "Sin dato")),
    el("small", unit),
  );
  return box;
}
function technical(title, data) {
  const detail = el("details", undefined, "technical");
  detail.append(el("summary", title), el("pre", JSON.stringify(data, null, 2)));
  return detail;
}
function assetName(name = "") {
  return name
    .replace(/^Storage\./i, "Batería ")
    .replace(/^Transformer\./i, "Transformador ")
    .replace(/^Line\./i, "Línea ");
}
function candidateLabel(c) {
  const group = c.candidate_id?.replace(/^[^-]+-/, "");
  const names = {
    all: "todos los recursos permitidos",
    idle: "baterías en reposo",
    downstream: "recursos aguas abajo",
    overrated: "prueba sobre el límite nominal",
  };
  return `${SCENARIOS[c.control]?.title ?? c.control ?? "Escenario"} · ${names[group] ?? (c.group?.length ? c.group.map(assetName).join(", ") : "recurso individual")}`;
}
function rememberStudy(id) {
  try {
    localStorage.setItem("derms.lastStudy", id);
    const url = new URL(location.href);
    url.searchParams.set("run", id);
    history.replaceState(null, "", url);
  } catch {
    /* The visible ID remains available if browser storage is disabled. */
  }
}
function localClock(value) {
  return new Intl.DateTimeFormat("es-CO", { dateStyle: "medium", timeStyle: "short" }).format(
    new Date(value),
  );
}
const STATUS = {
  FEASIBLE_OBSERVED: "Factible · verificado por OpenDSS",
  REJECTED: "Rechazado por el motor",
  VIOLATION_REMAINS: "Incumple límites eléctricos",
  INCOMPLETE: "Evidencia incompleta",
  RECONCILIATION_REQUIRED: "Requiere consultar el trabajo existente",
};

export async function studyPage(root) {
  root.innerHTML = `<section id="setupSection" class="card study-card">
    <div class="page-heading"><div><span class="eyebrow">01 · PREPARAR</span><h1>Simula y compara decisiones de energía</h1><p class="muted">Configura las baterías y comprueba sus efectos eléctricos con OpenDSS.</p></div><span class="tag">Caso experimental IEEE13</span></div>
    <div id="engineSource" class="connection-summary">Comprobando conexión con el motor…</div>
    <details class="technical"><summary>Detalles técnicos de la conexión</summary><pre id="engineDetails"></pre></details>
    <div class="scenario-cards"><article><span class="scenario-dot b0"></span><h3>Recursos disponibles <small>B0</small></h3><p>Optimiza las baterías sin bloqueos adicionales de disponibilidad. Es la referencia para comparar.</p></article><article><span class="scenario-dot b1"></span><h3>Restricción fija <small>B1</small></h3><p>Repite la optimización con la batería central fuera de servicio durante todo el estudio.</p></article><article><span class="scenario-dot b2"></span><h3>Restricciones temporales <small>B2</small></h3><p>Añade al bloqueo fijo una ventana de indisponibilidad. El grafo temporal modifica las consignas permitidas.</p></article></div>
    <form id="studyForm"><div class="form-grid">
      <label>Circuito<select id="case"><option value="research_ieee13">IEEE13 de investigación</option></select></label>
      <label>Inicio simulado · fecha, hora y zona<input id="studyStart" value="2025-01-01T00:00:00-05:00" required></label>
      <label>Duración (h)<input type="number" id="hours" value="24" min="1" max="168" required></label>
      <label>Intervalo entre pasos (min)<input type="number" id="minutes" value="30" min="1" max="60" required></label>
      <label>Demanda · multiplicador<input type="number" id="loadFactor" value="0.6" step="0.01" min="0.01" required></label>
      <label>Tensión máxima permitida (pu)<input type="number" id="vmax" value="1.06" step="0.01" required></label>
      <label>Equipo crítico a observar<select id="criticalAsset"><option>Transformer.xfm1</option></select></label>
      <label>Batería con restricción temporal<select id="restrictedResource"><option value="Storage.area_b">Storage.area_b</option></select></label>
      <label>No disponible desde · hora local<input id="fromHour" type="number" min="0" max="23" value="17"></label>
      <label>No disponible hasta · hora local<input id="toHour" type="number" min="1" max="24" value="20"></label>
      <label class="form-wide">Qué quieres ejecutar<select id="controlsMode"><option value="all">Comparar los tres: recursos disponibles, restricción fija y temporal</option><option value="B0">Recursos disponibles · prueba inicial (B0)</option><option value="B1">Batería central fuera de servicio · restricción fija (B1)</option><option value="B2">Bloqueo fijo y ventana de indisponibilidad · temporal (B2)</option></select></label>
    </div><div class="action-row"><button type="button" id="preflight">1. Validar circuito</button><button class="primary" type="submit">2. Ejecutar simulación</button></div></form>
    <p id="studyMessage" class="study-notice" role="status">Primero valida el circuito. Después ejecuta los escenarios que quieras comparar.</p>
    <div id="caseSummary"></div>
    <details id="networkPanel" hidden><summary>Ver conectividad de la red</summary><div id="network" style="height:320px"></div></details>
    <details class="technical"><summary>Opciones avanzadas e importación</summary><label>Modelo DSS/ZIP<input type="file" id="modelZip" accept=".zip,.dss"></label><button type="button" id="uploadModel">Importar al catálogo</button><label>Configuración avanzada (JSON)<textarea id="advancedStudy" rows="4" placeholder="Opcional: pesos y restricciones de PortfolioRequest"></textarea></label><pre id="inventoryDetails"></pre></details>
  </section>
  <section id="resultsSection" class="card study-card"><span class="eyebrow">02 · COMPARAR</span><h2>Resultados y evolución temporal</h2><p class="muted">Las curvas superponen el mejor candidato factible de cada escenario, con la misma unidad y eje de tiempo.</p>
    <div class="action-row"><label class="grow">ID del estudio guardado<input id="studyId" placeholder="Pega el ID para recuperar un estudio"></label><button id="readStudy">Abrir estudio</button></div>
    <div id="studyOutput"><div class="empty-state"><h3>Tus resultados aparecerán aquí</h3><p>Ejecuta una simulación o abre un estudio guardado. Compararás energía, potencia, tensiones y utilización de equipos.</p></div></div>
  </section>
  <section id="evidenceSection" class="card study-card"><span class="eyebrow">03 · COMPRENDER</span><h2>Conocimiento temporal y explicación</h2><p class="muted">Consulta las restricciones del grafo y pide a Ollama una explicación de los hechos guardados.</p>
    <div class="form-grid"><label>Candidato que quieres comprender<select id="explainCandidate"></select></label><label>Pregunta a Ollama<input id="explainQuestion" value="Cita el objetivo operativo J y explica su unidad."></label></div>
    <div class="action-row"><button type="button" id="inspectKnowledge">Ver evidencia del grafo</button><button type="button" class="primary" id="explainStudy">Explicar resultado con Ollama</button></div>
    <div id="knowledgeOutput"></div><div id="explainOutput"></div>
    <details class="technical"><summary>Consultar un trabajo nativo existente</summary><label>ID de sesión del motor<input id="nativeSession"></label><label>ID del trabajo<input id="nativeJob"></label><button type="button" id="inspectNative">Consultar sin reenviar comandos</button><pre id="nativeOutput"></pre></details>
  </section>`;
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
    byId("engineDetails").textContent = JSON.stringify(connection, null, 2);
    byId("engineSource").replaceChildren(
      el("strong", connection.mode === "AWS_CLOUDFRONT" ? "● OpenDSS en AWS" : "● Motor local"),
      el("span", connection.public_origin ?? "Destino pendiente"),
      el(
        "small",
        connection.ecs_images?.length
          ? "Imágenes de ejecución verificadas con ECS/ECR"
          : "Consulta los detalles de conexión",
      ),
    );
    if (connection.state === "BLOCKED_REMOTE_DESTINATION")
      throw new Error("Destino bloqueado: configure el opt-in exclusivamente en backend");
    const models = await request("/research/v1/cases");
    fill(
      byId("case"),
      models,
      (m) =>
        m.id === "research_ieee13" ? "IEEE13 de investigación · modelo experimental" : m.name,
      (m) => m.id,
    );
    byId("case").value = "research_ieee13";
  } catch (error) {
    message.textContent = error.message;
  }
  byId("preflight").onclick = async () => {
    byId("preflight").disabled = true;
    message.textContent = "Validando el circuito y sus datos en OpenDSS…";
    try {
      inventory = await request("/research/v1/preflight", "POST", { case: byId("case").value });
      byId("inventoryDetails").textContent = JSON.stringify(inventory, null, 2);
      const info = byId("caseSummary");
      info.replaceChildren();
      info.className = "metric-grid";
      for (const [label, value] of [
        ["Validación", inventory.status === "READY" ? "Circuito listo" : "Faltan datos"],
        ["Clientes", inventory.customers],
        ["Baterías", inventory.storage?.length],
        ["Líneas", inventory.lines?.length],
        ["Transformadores", inventory.transformers?.length],
      ])
        info.append(metric(label, value));
      if (inventory.status !== "READY")
        info.append(el("p", JSON.stringify(inventory.missing ?? [])));
      byId("networkPanel").hidden = false;
      fill(
        byId("criticalAsset"),
        [...inventory.transformers, ...inventory.lines],
        (a) => assetName(a.element),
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
      byId("networkPanel").ontoggle = () => {
        if (byId("networkPanel").open) {
          network.resize();
          network.fit();
        }
      };
      message.textContent =
        inventory.status === "READY"
          ? "Preflight listo. Inventario y conectividad provienen del motor."
          : "Faltan datos: revise el inventario antes de ejecutar.";
    } catch (error) {
      message.textContent = error.message;
    } finally {
      byId("preflight").disabled = false;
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
    byId("knowledgeOutput").textContent = "Consultando evidencias del candidato seleccionado…";
    try {
      const id = byId("studyId").value;
      const start = new Date(Date.parse(byId("studyStart").value)).toISOString();
      const end = new Date(Date.parse(start) + Number(byId("hours").value) * 3600000).toISOString();
      const data = await request(
        `/research/v1/portfolios/${encodeURIComponent(id)}/evidence?candidate_id=${encodeURIComponent(byId("explainCandidate").value)}&asset_id=${encodeURIComponent(byId("restrictedResource").value)}&start=${encodeURIComponent(start)}&end=${encodeURIComponent(end)}`,
      );
      const panel = byId("knowledgeOutput");
      panel.replaceChildren(el("h3", "Evidencias del recurso y su ventana temporal"));
      const claims = data.claims ?? [];
      panel.append(
        el(
          "p",
          `${claims.length} hechos de ${assetName(byId("restrictedResource").value)} para el candidato seleccionado. Son observaciones y restricciones guardadas; el grafo no calcula el flujo eléctrico.`,
        ),
      );
      const table = el("table");
      const body = el("tbody");
      const head = el("tr");
      for (const label of ["Dato", "Valor", "Unidad", "Fecha y hora"]) head.append(el("th", label));
      table.append(head);
      for (const claim of claims.slice(0, 16)) {
        const row = el("tr");
        for (const value of [
          {
            soc_after_kwh: "Energía almacenada",
            soc_after_percent: "Estado de carga",
            observed_kw: "Potencia observada",
            requested_kw: "Potencia solicitada",
            availability: "Disponibilidad",
            utilization: "Utilización",
            operational_objective: "Objetivo operativo J",
          }[claim.name] ?? claim.name,
          claim.value === "UNAVAILABLE"
            ? "No disponible"
            : claim.value === "AVAILABLE"
              ? "Disponible"
              : typeof claim.value === "number"
                ? number(claim.value, 4)
                : claim.value,
          claim.unit,
          claim.time ? localClock(claim.time) : "Ventana del estudio",
        ])
          row.append(el("td", value));
        body.append(row);
      }
      table.append(body);
      panel.append(table);
      panel.append(technical("Citas y evidencia completa", data));
    } catch (error) {
      byId("knowledgeOutput").textContent = error.message;
    }
  };
  function render(result) {
    for (const canvas of output.querySelectorAll("canvas")) clearSeries(canvas);
    output.replaceChildren();
    rememberStudy(result.request_id);
    if (result.request) {
      for (const [id, key] of [
        ["studyStart", "start"],
        ["hours", "hours"],
        ["minutes", "step_minutes"],
        ["loadFactor", "load_multiplier"],
        ["vmax", "voltage_max_pu"],
      ]) {
        if (result.request[key] != null) byId(id).value = result.request[key];
      }
    }
    if (result.status !== "RECONCILIATION_REQUIRED") {
      byId("nativeSession").value = result.session_id ?? "";
      byId("nativeJob").value = result.candidates?.at(-1)?.job_id ?? "";
    }
    const candidates = result.candidates ?? [];
    fill(byId("explainCandidate"), candidates, candidateLabel, (c) => c.candidate_id);
    const preferred =
      result.controls?.B2?.best_candidate_id ??
      result.controls?.B0?.best_candidate_id ??
      result.controls?.B1?.best_candidate_id;
    if (preferred) byId("explainCandidate").value = preferred;
    const winners = Object.entries(result.controls ?? {})
      .map(([control, decision]) =>
        candidates.find(
          (c) =>
            c.control === control &&
            c.candidate_id === decision.best_candidate_id &&
            c.steps?.length,
        ),
      )
      .filter(Boolean);
    const feasible = candidates.filter((c) => c.assessment.status === "FEASIBLE_OBSERVED").length;
    const stats = el("div", undefined, "metric-grid");
    stats.append(
      metric(
        "Origen",
        result.source?.mode === "AWS_CLOUDFRONT"
          ? "OpenDSS · AWS"
          : result.source?.mode === "LOCAL_REVIEW"
            ? "Motor local"
            : "No registrado",
      ),
      metric("Propuestas evaluadas", candidates.length),
      metric("Factibles", feasible),
      metric("Rechazadas o incompletas", candidates.length - feasible),
    );
    output.append(stats);
    const toolbar = el("div", undefined, "action-row");
    for (const [label, format] of [
      ["Descargar resumen CSV", "csv"],
      ["Descargar evidencia JSON", "json"],
    ]) {
      const link = el("a", label, "button-link");
      link.href = `/api/research/v1/portfolios/${encodeURIComponent(result.request_id)}/export?format=${format}`;
      link.download = `estudio.${format}`;
      toolbar.append(link);
    }
    const png = el("button", "Descargar gráfica de energía PNG");
    png.disabled = !winners.length;
    png.onclick = () => {
      const canvas = output.querySelector("canvas");
      if (canvas) {
        const a = el("a");
        a.href = canvas.toDataURL("image/png");
        a.download = "energia-comparada.png";
        a.click();
      }
    };
    toolbar.append(png);
    output.append(toolbar);
    const cards = el("div", undefined, "scenario-cards result-scenarios");
    for (const [control, decision] of Object.entries(result.controls ?? {})) {
      const best = winners.find((c) => c.control === control);
      const card = el("article");
      card.style.borderTopColor = SCENARIOS[control]?.color ?? "#44bde8";
      card.append(el("h3", `${SCENARIOS[control]?.title ?? control} (${control})`));
      card.append(
        el(
          "p",
          control === "B0"
            ? "Sin bloqueos adicionales de disponibilidad."
            : control === "B1"
              ? `Bloqueo fijo: ${(result.request?.static_unavailable ?? []).map(assetName).join(", ") || "ninguno configurado"}.`
              : `Bloqueo fijo y ${result.request?.events?.length ?? 0} ventana(s) del grafo temporal.`,
        ),
      );
      card.append(
        el(
          "div",
          best ? `J = ${number(best.assessment.objective, 6)}` : "Sin candidato factible",
          "score",
        ),
      );
      const zone = best?.native?.reliability?.zone;
      card.append(
        el("p", `SAIDI: ${number(zone?.saidi_hours_per_customer_year, 6)} h/cliente/año`),
        el(
          "p",
          `SAIFI: ${number(zone?.saifi_interruptions_per_customer_year, 6)} interrupciones/cliente/año`,
          "small",
        ),
      );
      if (best)
        card.append(
          el("small", `${best.steps.length} pasos nativos · mejor propuesta factible evaluada`),
        );
      cards.append(card);
    }
    output.append(
      cards,
      el(
        "p",
        "J es una puntuación operativa sin unidad. Las restricciones cambian entre escenarios: un menor valor no demuestra por sí solo una mejora de confiabilidad ni un óptimo global.",
        "muted small",
      ),
      el(
        "p",
        "SAIDI y SAIFI son estimaciones anuales de OpenDSS con tasas asumidas, no cortes medidos ni valores instantáneos de estas curvas.",
        "study-notice",
      ),
    );
    if (winners.length) {
      const controls = el("div", undefined, "plot-controls");
      const batteryLabel = el("label", "Batería para comparar");
      const battery = el("select");
      battery.id = "plotStorage";
      batteryLabel.htmlFor = battery.id;
      const equipmentLabel = el("label", "Línea o transformador para comparar");
      const equipment = el("select");
      equipment.id = "plotAsset";
      equipmentLabel.htmlFor = equipment.id;
      const first = winners[0].steps[0];
      fill(
        battery,
        first.storage ?? [],
        (s) => assetName(s.asset_id),
        (s) => s.asset_id,
      );
      fill(
        equipment,
        first.assets ?? [],
        (a) => assetName(a.asset_id),
        (a) => a.asset_id,
      );
      if ([...battery.options].some((o) => o.value.toLowerCase() === "storage.area_b"))
        battery.value = [...battery.options].find(
          (o) => o.value.toLowerCase() === "storage.area_b",
        ).value;
      if ([...equipment.options].some((o) => o.value === result.critical_asset))
        equipment.value = result.critical_asset;
      batteryLabel.append(battery);
      equipmentLabel.append(equipment);
      controls.append(batteryLabel, equipmentLabel);
      output.append(controls);
      const timeSuffix = result.request?.start?.match(/(Z|[+-]\d{2}:\d{2})$/)?.[1] ?? "Z";
      const offset =
        timeSuffix === "Z"
          ? 0
          : (timeSuffix[0] === "-" ? -1 : 1) *
            (Number(timeSuffix.slice(1, 3)) * 60 + Number(timeSuffix.slice(4)));
      const zone = timeSuffix === "Z" ? "UTC" : `UTC${timeSuffix}`;
      output.append(
        el(
          "p",
          `Inicio: ${result.request?.start ?? "no registrado"} · Resolución: ${result.request?.step_minutes ?? "no registrada"} min · Eje horario: ${zone}.`,
          "muted",
        ),
      );
      const grid = el("div", undefined, "comparison-charts");
      output.append(grid);
      const redraw = () => {
        for (const canvas of grid.querySelectorAll("canvas")) clearSeries(canvas);
        grid.replaceChildren();
        const rows = new Map();
        const rowAt = (stamp) => {
          const key = Date.parse(stamp);
          if (!rows.has(key)) rows.set(key, { timestamp: new Date(key).toISOString() });
          return rows.get(key);
        };
        for (const c of winners) {
          for (const step of c.steps) {
            const s = step.storage.find((s) => s.asset_id === battery.value);
            const a = step.assets.find((a) => a.asset_id === equipment.value);
            const r = rowAt(step.interval_end_utc);
            const k = c.control;
            Object.assign(r, {
              [`${k}_energy`]: s?.soc_after_kwh,
              [`${k}_soc`]: s?.soc_after_percent,
              [`${k}_observed`]: s?.observed_kw,
              [`${k}_requested`]: s?.requested_kw,
              [`${k}_discharge`]: s == null ? null : Math.max(0, s.requested_kw),
              [`${k}_utilization`]: a?.utilization == null ? null : a.utilization * 100,
              [`${k}_current`]: a?.currents_a?.length ? Math.max(...a.currents_a) : null,
              [`${k}_overload`]: a?.overload_hours,
              [`${k}_loss`]: step.loss_kw,
              [`${k}_vmin`]: step.min_voltage_pu,
              [`${k}_vmax`]: step.max_voltage_pu,
            });
          }
          const initial = c.steps[0];
          const s = initial.storage.find((s) => s.asset_id === battery.value);
          const r = rowAt(initial.interval_start_utc);
          r[`${c.control}_energy`] = s?.soc_before_kwh;
          r[`${c.control}_soc`] = s?.soc_before_percent;
          r[`${c.control}_discharge`] = s == null ? null : Math.max(0, s.requested_kw);
        }
        const data = [...rows.entries()]
          .sort((a, b) => a[0] - b[0])
          .map(([, r]) => ({
            ...r,
            normalLimit: 100,
            lowerVoltage: result.request?.voltage_min_pu ?? 0.95,
            upperVoltage: result.request?.voltage_max_pu ?? 1.06,
          }));
        // Reconstruct the existing MILP inputs; this does not rerun the study.
        for (const row of data) {
          const local = new Date(Date.parse(row.timestamp) + offset * 60000);
          // End timestamps display the price of the preceding interval.
          const elapsed = Date.parse(row.timestamp) - Date.parse(result.request.start);
          const intervalLocal = new Date(local.getTime() - (elapsed > 0 ? 1 : 0));
          row.buyPrice = intervalLocal.getUTCHours() >= 17 && intervalLocal.getUTCHours() < 20 ? 0.5 : 0.1;
        }
        const plots = [
          ["dispatchReason", `Cuándo entrega la batería y qué precio evita · ${assetName(battery.value)}`, "Entrega solicitada (kW)"],
          ["buyPrice", "Precio de compra utilizado por el MILP", "Precio (AUD/kWh)"],
          ["energy", `Energía almacenada · ${assetName(battery.value)}`, "Energía (kWh)"],
          ["soc", "Estado de carga de la batería", "Estado de carga (%)"],
          ["observed", "Potencia de la batería · solicitada y observada", "Potencia (kW)"],
          [
            "utilization",
            `Utilización · ${assetName(equipment.value)}`,
            "Utilización de capacidad nominal (%)",
          ],
          ["vmin", "Tensiones mínima y máxima de la red", "Tensión (pu)"],
          ["loss", "Pérdidas eléctricas de la red", "Pérdidas (kW)"],
          ["current", `Corriente · ${assetName(equipment.value)}`, "Corriente reportada (A)"],
          ["overload", "Tiempo acumulado de sobrecarga del equipo", "Duración de sobrecarga (h)"],
        ];
        for (const [key, title, unit] of plots) {
          const box = el("figure", undefined, "comparison-plot");
          const frame = el("div", undefined, "plot-canvas");
          const canvas = el("canvas");
          canvas.id = `compare-${key}`;
          canvas.setAttribute("role", "img");
          canvas.setAttribute(
            "aria-label",
            `${title}. Eje horizontal: fecha y hora simulada ${zone}. Eje vertical: ${unit}. Escenarios superpuestos.`,
          );
          frame.append(canvas);
          box.append(
            frame,
            el(
              "figcaption",
              `${unit} · ${key === "observed" ? "Continua: observada · Discontinua: solicitada" : key === "vmin" ? "Continua: mínima · Discontinua: máxima" : `Fecha y hora simulada (${zone})`}`,
            ),
          );
          if (key === "dispatchReason" || key === "buyPrice") {
            box.append(el("figcaption", key === "dispatchReason"
              ? "Curvas de colores: entrega positiva solicitada (eje izquierdo). Morado discontinuo: precio de compra (eje derecho). El MILP prioriza evitar compras caras (17–20 h), pero también puede gastar energía inicial fuera de punta: permite terminar con el 70% de la energía inicial prevista. Las horas baratas tienen el mismo precio; el pulso de la mañana no demuestra una sobrecarga ni que esa hora sea especial."
              : "Tarifa experimental: 0,50 AUD/kWh entre 17:00 y 20:00; 0,10 el resto. Reconstruida de la política del estudio, no es una tarifa contratada."));
          }
          grid.append(box);
          const fields = key === "dispatchReason"
            ? [
                ...winners.map((c) => ({ key: `${c.control}_discharge`, label: SCENARIOS[c.control].title, color: SCENARIOS[c.control].color, stepped: "before" })),
                { key: "buyPrice", label: "Precio de compra · eje derecho", color: "#c89ff6", dashed: true, stepped: "before", yAxisID: "price", unit: "AUD/kWh" },
              ]
            : key === "buyPrice"
            ? [{ key, label: "Tarifa supuesta · común a los escenarios", color: "#c89ff6", stepped: "before" }]
            : winners.flatMap((c) => {
            const base = {
              key: `${c.control}_${key}`,
              label: SCENARIOS[c.control].title,
              color: SCENARIOS[c.control].color,
            };
            if (key === "observed")
              return [
                { ...base },
                {
                  ...base,
                  key: `${c.control}_requested`,
                  hideLegend: true,
                  label: `${base.label} · solicitada`,
                  dashed: true,
                },
              ];
            if (key === "vmin")
              return [
                { ...base },
                {
                  ...base,
                  key: `${c.control}_vmax`,
                  hideLegend: true,
                  label: `${base.label} · máxima`,
                  dashed: true,
                },
              ];
            return [base];
          });
          if (key === "utilization")
            fields.push({
              key: "normalLimit",
              label: "Límite normal del equipo",
              color: "#ed8686",
              dashed: true,
            });
          if (key === "vmin")
            fields.push(
              { key: "lowerVoltage", label: "Límites del estudio", color: "#ed8686", dashed: true },
              {
                key: "upperVoltage",
                label: "Límite superior",
                hideLegend: true,
                color: "#ed8686",
                dashed: true,
              },
            );
          drawSeries(canvas, data, title, fields, {
            labelKey: "timestamp",
            xTitle: `Fecha y hora simulada (${zone})`,
            yTitle: unit,
            timeOffsetMinutes: offset,
            ...(key === "dispatchReason" ? { rightAxisTitle: "Precio de compra (AUD/kWh)" } : {}),
          });
        }
      };
      battery.onchange = redraw;
      equipment.onchange = redraw;
      redraw();
      output.append(
        el(
          "p",
          "Potencia positiva: descarga hacia la red; negativa: carga o consumo en reposo. La energía y el SOC son lecturas nativas del motor.",
          "muted small",
        ),
      );
    } else
      output.append(
        el(
          "p",
          STATUS[result.status] ??
            "No hay series de un candidato factible para graficar. Consulta el estado y las evidencias.",
          "study-notice",
        ),
      );
    const detail = el("details");
    detail.append(el("summary", `Ver las ${candidates.length} propuestas y sus motivos`));
    const wrap = el("div", undefined, "table-scroll");
    const table = el("table");
    const head = el("tr");
    for (const title of [
      "Escenario y propuesta",
      "Validación física",
      "J (sin unidad)",
      "Observación",
    ])
      head.append(el("th", title));
    table.append(head);
    for (const c of candidates) {
      const row = el("tr");
      const reason = c.candidate_id.endsWith("overrated")
        ? "Prueba con consigna superior a la potencia nominal."
        : c.assessment.reasons?.join(" · ") ||
          (c.assessment.violations?.length
            ? `${c.assessment.violations.length} límites incumplidos`
            : "");
      for (const value of [
        candidateLabel(c),
        STATUS[c.assessment.status] ?? c.assessment.status,
        number(c.assessment.objective, 6),
        reason,
      ])
        row.append(el("td", value));
      table.append(row);
    }
    wrap.append(table);
    detail.append(wrap);
    output.append(detail);
    output.append(
      technical("Identificadores y trazabilidad técnica", {
        run_id: result.request_id,
        session_id: result.session_id,
        fingerprint: result.model_fingerprint,
        source: result.source,
        engine_version: result.engine_version,
        jobs: candidates.map((c) => ({
          candidate: candidateLabel(c),
          job_id: c.job_id,
          status: c.assessment.status,
        })),
      }),
    );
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
      const panel = byId("explainOutput");
      const explanation = answer.explanation;
      panel.replaceChildren(
        el(
          "h3",
          explanation.generation === "REAL_MODEL_RESPONSE"
            ? "Explicación con Ollama real"
            : "Estado de la explicación",
        ),
      );
      panel.append(
        el(
          "p",
          (explanation.answer ?? explanation.reason ?? explanation.status)
            .replace(/\[urn:[^\]]+\]/g, "")
            .replaceAll("operational_objective", "Objetivo operativo J")
            .replaceAll("soc_after_kwh", "Energía almacenada")
            .replaceAll("SIMULATED", "Simulado")
            .replaceAll("DERIVED", "Calculado")
            .replaceAll("ASSUMED", "Supuesto")
            .replaceAll("dimensionless", "sin unidad"),
          "explanation-answer",
        ),
      );
      panel.append(
        el(
          "p",
          `Modelo: ${explanation.model ?? "no disponible"} · ${{ CITED_CLAIMS_ONLY: "Hechos citados y verificados", NO_DATA: "Sin datos para esta consulta", UNAVAILABLE: "Servicio no disponible", DISABLED: "Servicio desactivado" }[explanation.status] ?? explanation.status}`,
          "muted small",
        ),
      );
      if (explanation.citations?.length)
        panel.append(
          el(
            "p",
            `${explanation.citations.length} ${explanation.citations.length === 1 ? "referencia verificable" : "referencias verificables"} a este estudio.`,
            "muted",
          ),
        );
      panel.append(technical("Ver citas y trazabilidad", answer));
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
        controls:
          byId("controlsMode").value === "all" ? ["B0", "B1", "B2"] : [byId("controlsMode").value],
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
      payload.request_id = requestId;
      rememberStudy(requestId);
      message.textContent =
        "Preparando candidatos y solicitando su simulación a OpenDSS… Guarda el ID para recuperar el estudio.";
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
        message.textContent = progress.result_available
          ? "Resultados listos. Preparando la comparación…"
          : `Simulación en curso · ${last?.data?.candidate_id ? candidateLabel({ candidate_id: last.data.candidate_id, control: last.data.candidate_id.split("-")[0] }) : "Preparando recursos"} · ${last?.data?.completed_steps !== undefined ? `${last.data.completed_steps} pasos calculados` : "Esperando respuesta del motor"}. Puedes consultar este mismo ID si recargas.`;
        if (progress.result_available) break;
        if (Date.now() > deadline)
          throw new Error("Tiempo de seguimiento agotado; consulte el mismo ID");
      }
      const record = await request(`/research/v1/portfolios/${requestId}`);
      render(record.result);
      document.getElementById("resultsSection").scrollIntoView({ behavior: "smooth" });
      launched = record.result.status === "RECONCILIATION_REQUIRED";
      message.textContent =
        "Simulación terminada. Compara los escenarios en la sección Resultados.";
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
        localStorage.setItem("derms.lastStudy", record.request_id ?? byId("studyId").value);
        message.textContent = "Estudio guardado recuperado. No se ejecutó otra simulación.";
        root.querySelector('button[type="submit"]').disabled =
          record.status === "RECONCILIATION_REQUIRED";
      } else
        message.textContent = `${record.status}; consulte el ID existente, no duplique comandos`;
    } catch (error) {
      message.textContent = error.message;
    }
  };
  const savedRun =
    new URLSearchParams(location.search).get("run") ?? localStorage.getItem("derms.lastStudy");
  if (savedRun) {
    byId("studyId").value = savedRun;
    await byId("readStudy").onclick();
  }
  byId("case").onchange = () => {
    inventory = null;
    message.textContent = "Valide el nuevo circuito.";
  };
}
