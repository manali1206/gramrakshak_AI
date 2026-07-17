// AI GramRakshak — frontend logic
// Wires each panel's form to its Flask API endpoint and renders results.

function setLive(mod) {
  const el = document.querySelector(`.status-strip__item[data-mod="${mod}"]`);
  if (el) el.classList.add("live");
}

function levelClass(level) {
  return (level || "").toLowerCase();
}

/* ---------------- CROP DISEASE DETECTION ---------------- */
const cropFile = document.getElementById("cropFile");
const cropPreview = document.getElementById("cropPreview");
const cropForm = document.getElementById("cropForm");

cropFile.addEventListener("change", () => {
  const file = cropFile.files[0];
  if (!file) return;
  const reader = new FileReader();
  reader.onload = (e) => {
    cropPreview.src = e.target.result;
    cropPreview.hidden = false;
    document.querySelector("#cropDrop .dropzone__label").textContent = file.name;
  };
  reader.readAsDataURL(file);
});

cropForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  if (!cropFile.files[0]) return;
  const btn = cropForm.querySelector("button");
  btn.disabled = true; btn.textContent = "Analyzing...";

  const fd = new FormData();
  fd.append("image", cropFile.files[0]);

  try {
    const res = await fetch("/api/crop-detect", { method: "POST", body: fd });
    const data = await res.json();
    if (data.error) { alert(data.error); return; }

    const sevMap = { none: "low", mild: "moderate", moderate: "moderate", severe: "high" };
    const badgeClass = sevMap[data.severity] || "moderate";

    document.getElementById("cropBadge").textContent = data.severity.toUpperCase();
    document.getElementById("cropBadge").className = "badge " + badgeClass;
    document.getElementById("cropLabel").textContent = data.label;
    document.getElementById("cropConfidence").textContent = data.confidence;
    document.getElementById("cropConfidenceBar").style.width = data.confidence + "%";
    document.getElementById("cropAdvice").textContent = data.advice;

    const dist = data.color_distribution;
    document.getElementById("cropDist").innerHTML = Object.entries(dist)
      .map(([k, v]) => `<span><span class="k">${k.replace("_", " ")}:</span> ${v}%</span>`)
      .join("");

    document.getElementById("cropResult").hidden = false;
    setLive("crop");
  } catch (err) {
    alert("Could not reach the server. Is app.py running?");
  } finally {
    btn.disabled = false; btn.textContent = "Analyze Leaf";
  }
});

/* ---------------- DISASTER ALERTS ---------------- */
const disasterForm = document.getElementById("disasterForm");

disasterForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const village = document.getElementById("villageInput").value.trim();
  if (!village) return;
  const btn = disasterForm.querySelector("button");
  btn.disabled = true; btn.textContent = "Checking...";

  try {
    const res = await fetch(`/api/disaster-alert?village=${encodeURIComponent(village)}`);
    const data = await res.json();

    document.getElementById("disasterBadge").textContent = data.overall_risk.toUpperCase();
    document.getElementById("disasterBadge").className = "badge " + levelClass(data.overall_risk);
    document.getElementById("disasterVillage").textContent = data.village;

    const r = data.reading;
    document.getElementById("disasterReading").innerHTML = `
      <span><span class="k">Rainfall:</span> ${r.rainfall_mm_24h} mm/24h</span>
      <span><span class="k">Temp:</span> ${r.temperature_c}°C</span>
      <span><span class="k">Humidity:</span> ${r.humidity_pct}%</span>
      <span><span class="k">Wind:</span> ${r.wind_kmph} km/h</span>
      <span><span class="k">Source:</span> ${r.source}</span>
    `;

    document.getElementById("disasterAlerts").innerHTML = data.alerts.map(a => `
      <li class="${levelClass(a.level)}">
        <span class="tag">${a.type} · ${a.level}</span>
        ${a.message}
      </li>`).join("");

    document.getElementById("disasterTime").textContent = "Checked " + data.checked_at;
    document.getElementById("disasterResult").hidden = false;
    setLive("disaster");
  } catch (err) {
    alert("Could not reach the server. Is app.py running?");
  } finally {
    btn.disabled = false; btn.textContent = "Check Risk";
  }
});

/* ---------------- WATER QUALITY ---------------- */
const waterForm = document.getElementById("waterForm");

waterForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const btn = waterForm.querySelector("button");
  btn.disabled = true; btn.textContent = "Assessing...";

  const payload = {
    ph: document.getElementById("waterPh").value,
    tds: document.getElementById("waterTds").value,
    turbidity: document.getElementById("waterTurbidity").value,
    chlorine: document.getElementById("waterChlorine").value,
  };

  try {
    const res = await fetch("/api/water-quality", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const data = await res.json();
    if (data.error) { alert(data.error); return; }

    document.getElementById("waterBadge").textContent = data.status.toUpperCase();
    document.getElementById("waterBadge").className = "badge " + data.level;
    document.getElementById("waterStatus").textContent = data.status;
    document.getElementById("waterScore").textContent = data.score;
    document.getElementById("waterScoreBar").style.width = data.score + "%";
    document.getElementById("waterIssues").innerHTML = data.issues
      .map(i => `<li class="${data.level === 'safe' ? 'low' : data.level === 'caution' ? 'moderate' : 'high'}">${i}</li>`)
      .join("");

    document.getElementById("waterResult").hidden = false;
    setLive("water");
  } catch (err) {
    alert("Could not reach the server. Is app.py running?");
  } finally {
    btn.disabled = false; btn.textContent = "Assess Water";
  }
});

/* ---------------- HEALTH SYMPTOM CHECKER ---------------- */
const healthForm = document.getElementById("healthForm");

healthForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const checked = [...document.querySelectorAll('#symptomGrid input:checked')].map(i => i.value);
  if (checked.length === 0) { alert("Select at least one symptom."); return; }
  const btn = healthForm.querySelector("button");
  btn.disabled = true; btn.textContent = "Checking...";

  try {
    const res = await fetch("/api/health-check", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ symptoms: checked }),
    });
    const data = await res.json();
    if (data.error) { alert(data.error); return; }

    document.getElementById("healthBadge").textContent = data.overall_urgency.toUpperCase();
    document.getElementById("healthBadge").className = "badge " + levelClass(data.overall_urgency);

    document.getElementById("healthConditions").innerHTML = data.possible_conditions.map(c => `
      <div class="condition-card ${levelClass(c.urgency)}">
        <h3>${c.condition}</h3>
        <p>${c.advice}</p>
      </div>`).join("");

    document.getElementById("healthDisclaimer").textContent = data.disclaimer;
    document.getElementById("healthResult").hidden = false;
    setLive("health");
  } catch (err) {
    alert("Could not reach the server. Is app.py running?");
  } finally {
    btn.disabled = false; btn.textContent = "Check Symptoms";
  }
});
