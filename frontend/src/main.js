import "./styles/tokens.css";
import "./styles/app.css";
import { api } from "./api.js";
import { studyPage } from "./pages/study.js";

const app = document.getElementById("app");
app.innerHTML = `<header class="shell-header"><div class="brand"><div class="brand-icon">⬡</div>
<div><b>DERMS <span>TKG</span></b><small>Decisiones verificadas con OpenDSS</small></div></div>
<nav aria-label="Navegación principal"><button class="active" data-section="setupSection">Preparar simulación</button><button data-section="resultsSection">Comparar resultados</button><button data-section="evidenceSection">Conocimiento y explicación</button></nav>
</header><div id="statusBar" class="status-shell" aria-live="polite"></div><main class="page" id="page"></main>
<footer>Prototipo experimental · OpenDSS calcula la física · DERMS coordina las decisiones</footer>`;
app.querySelectorAll("nav button").forEach((button) => {
  button.onclick = () => {
    app
      .querySelectorAll("nav button")
      .forEach((item) => item.classList.toggle("active", item === button));
    document
      .getElementById(button.dataset.section)
      ?.scrollIntoView({ behavior: "smooth", block: "start" });
  };
});
async function refreshStatus() {
  const target = app.querySelector("#statusBar");
  try {
    const data = await api.status();
    const motor = data.remote?.state === "HEALTHY";
    const llm = data.llm?.status === "READY";
    target.replaceChildren();
    for (const [text, ready] of [
      [motor ? "● Motor eléctrico conectado" : "● Motor sin conexión", motor],
      [llm ? "● Ollama disponible" : "Ollama no disponible", llm],
    ]) {
      const badge = document.createElement("span");
      badge.className = `state-pill ${ready ? "success" : "danger"}`;
      badge.textContent = text;
      target.append(badge);
    }
    const help = document.createElement("span");
    help.className = "muted small";
    help.textContent = "Los estudios y sus evidencias se conservan aunque cierres la interfaz.";
    target.append(help);
  } catch {
    target.textContent =
      "El backend local no responde. Inicia la plataforma; tus estudios guardados se conservan.";
  }
}
await refreshStatus();
await studyPage(app.querySelector("#page"));
setInterval(refreshStatus, 15000);
