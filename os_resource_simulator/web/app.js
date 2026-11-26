const PALETTE = ["#38bdf8", "#818cf8", "#34d399", "#fbbf24", "#f472b6", "#fb7185", "#a78bfa", "#2dd4bf"];

const TAB_TITLES = {
  overview: ["Overview & Host OS Telemetry", "Real-time Bash telemetry and cross-module resource-management analytics"],
  cpu: ["CPU Process Scheduling", "Simulate FCFS, SJF, SRTF, Priority, and Round Robin with interactive Gantt charts"],
  memory: ["Memory Management", "Analyze FIFO, LRU, and Optimal page replacement plus contiguous partition allocation"],
  deadlock: ["Deadlock Avoidance (Banker's Algorithm)", "Verify safe states, compute Need matrices, and test dynamic resource requests"],
  disk: ["Storage & Disk Arm Scheduling", "Visualize cylinder seek paths across FCFS, SSTF, SCAN, C-SCAN, and LOOK"],
  logs: ["Activity & Validation Logs", "Audit simulation runs, validation errors, and Bash bridge executions"]
};

function showAlert(msg, type = "error") {
  const errEl = document.getElementById("error-banner");
  const infoEl = document.getElementById("info-banner");
  errEl.classList.add("hidden");
  infoEl.classList.add("hidden");
  const target = type === "error" ? errEl : infoEl;
  target.textContent = msg;
  target.classList.remove("hidden");
  setTimeout(() => target.classList.add("hidden"), 6000);
}

async function apiCall(url, method = "GET", body = null) {
  const opts = { method, headers: {} };
  if (body !== null) {
    opts.headers["Content-Type"] = "application/json";
    opts.body = JSON.stringify(body);
  }
  const resp = await fetch(url, opts);
  const data = await resp.json();
  if (!resp.ok) {
    throw new Error(data.error || `HTTP ${resp.status}`);
  }
  return data;
}

function renderKPIs(containerId, items) {
  const el = document.getElementById(containerId);
  el.innerHTML = items.map(k => `
    <div class="kpi-card">
      <div class="kpi-label">${k.label}</div>
      <div class="kpi-value">${k.value}</div>
      ${k.sub ? `<div class="kpi-sub">${k.sub}</div>` : ""}
    </div>
  `).join("");
}

function renderSimpleBarChart(containerId, title, labels, values, unit = "") {
  const el = document.getElementById(containerId);
  const maxVal = Math.max(...values, 1);
  const width = 460;
  const barH = 26;
  const gap = 12;
  const height = 44 + labels.length * (barH + gap);

  const bars = labels.map((lbl, i) => {
    const w = Math.max(4, Math.round((values[i] / maxVal) * 260));
    const y = 36 + i * (barH + gap);
    const color = PALETTE[i % PALETTE.length];
    return `
      <text x="8" y="${y + 17}" fill="#cbd5e1" font-size="12" font-weight="600">${lbl}</text>
      <rect x="100" y="${y}" width="${w}" height="${barH}" rx="5" fill="${color}" />
      <text x="${108 + w}" y="${y + 17}" fill="#f1f5f9" font-size="12">${values[i]}${unit}</text>
    `;
  }).join("");

  el.innerHTML = `
    <svg width="100%" viewBox="0 0 ${width} ${height}">
      <text x="8" y="20" fill="#94a3b8" font-size="13" font-weight="700">${title}</text>
      ${bars}
    </svg>
  `;
}

// --- Navigation ---
document.querySelectorAll(".nav-item").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".nav-item").forEach(b => b.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach(p => p.classList.remove("active"));
    btn.classList.add("active");
    const tab = btn.dataset.tab;
    document.getElementById(`tab-${tab}`).classList.add("active");
    document.getElementById("page-title").textContent = TAB_TITLES[tab][0];
    document.getElementById("page-subtitle").textContent = TAB_TITLES[tab][1];
    if (tab === "logs") loadLogs();
  });
});

// --- Telemetry & Overview ---
async function loadTelemetry() {
  try {
    const t = await apiCall("/api/telemetry");
    renderKPIs("telemetry-grid", [
      { label: "Operating System", value: t.os_name, sub: t.hostname },
      { label: "CPU Cores", value: t.cpu_cores, sub: `Load: ${t.load_average}` },
      { label: "Memory Used", value: `${t.memory_used_mb} MB`, sub: `of ${t.memory_total_mb} MB` },
      { label: "Root Disk", value: t.disk_usage },
      { label: "Active Processes", value: t.process_count, sub: t.uptime }
    ]);
  } catch (err) {
    showAlert(err.message);
  }
}

async function runFullAnalysis() {
  try {
    const res = await apiCall("/api/analyze");
    const el = document.getElementById("overview-analysis");
    el.innerHTML = `
      <div class="kpi-card">
        <div class="kpi-label">Best CPU Scheduler (Avg Wait)</div>
        <div class="kpi-value">${res.cpu.best_waiting_algorithm}</div>
        <div class="kpi-sub">Best Turnaround: ${res.cpu.best_turnaround_algorithm}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Best Page Replacement</div>
        <div class="kpi-value">${res.memory.best_algorithm}</div>
        <div class="kpi-sub">Lowest page faults on sample trace</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Banker's Safety Check</div>
        <div class="kpi-value">${res.deadlock.is_safe ? "SAFE" : "UNSAFE"}</div>
        <div class="kpi-sub">${res.deadlock.safe_sequence.join(" -> ")}</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-label">Best Disk Scheduler</div>
        <div class="kpi-value">${res.disk.best_algorithm}</div>
        <div class="kpi-sub">Minimum total head movement</div>
      </div>
    `;
    showAlert("Full comparison completed and exported to output_traces/.", "info");
  } catch (err) {
    showAlert(err.message);
  }
}

// --- CPU Scheduling ---
function addProcessRow(p = { pid: "P6", arrival: 0, burst: 4, priority: 1 }) {
  const tbody = document.querySelector("#cpu-input-table tbody");
  const tr = document.createElement("tr");
  tr.innerHTML = `
    <td><input class="p-pid" value="${p.pid}" /></td>
    <td><input class="p-arr" type="number" value="${p.arrival}" /></td>
    <td><input class="p-burst" type="number" value="${p.burst}" /></td>
    <td><input class="p-prio" type="number" value="${p.priority}" /></td>
    <td><button class="btn btn-danger btn-sm btn-del-row">X</button></td>
  `;
  tr.querySelector(".btn-del-row").addEventListener("click", () => tr.remove());
  tbody.appendChild(tr);
}

function readProcessesFromTable() {
  const rows = [...document.querySelectorAll("#cpu-input-table tbody tr")];
  return rows.map(tr => ({
    pid: tr.querySelector(".p-pid").value.trim(),
    arrival: Number(tr.querySelector(".p-arr").value),
    burst: Number(tr.querySelector(".p-burst").value),
    priority: Number(tr.querySelector(".p-prio").value)
  }));
}

function renderGantt(gantt) {
  const el = document.getElementById("cpu-gantt");
  if (!gantt.length) { el.innerHTML = ""; return; }
  const maxT = Math.max(...gantt.map(g => g.end), 1);
  const width = 620;
  const pad = 16;
  const usable = width - pad * 2;
  const pidColors = {};
  let colorIdx = 0;

  const rects = gantt.map(seg => {
    if (seg.pid !== "IDLE" && !pidColors[seg.pid]) {
      pidColors[seg.pid] = PALETTE[colorIdx++ % PALETTE.length];
    }
    const x = pad + (seg.start / maxT) * usable;
    const w = Math.max(18, ((seg.end - seg.start) / maxT) * usable);
    const fill = seg.pid === "IDLE" ? "#475569" : pidColors[seg.pid];
    return `
      <rect x="${x}" y="14" width="${w}" height="38" rx="4" fill="${fill}" stroke="#0f172a" stroke-width="1.5" />
      <text x="${x + w / 2}" y="37" text-anchor="middle" fill="#0f172a" font-size="12" font-weight="700">${seg.pid}</text>
      <text x="${x}" y="68" text-anchor="middle" fill="#94a3b8" font-size="11">${seg.start}</text>
    `;
  }).join("");

  const lastEnd = gantt[gantt.length - 1].end;
  el.innerHTML = `
    <svg width="100%" viewBox="0 0 ${width} 80">
      ${rects}
      <text x="${pad + usable}" y="68" text-anchor="middle" fill="#94a3b8" font-size="11">${lastEnd}</text>
    </svg>
  `;
}

async function runCPU() {
  try {
    const processes = readProcessesFromTable();
    const algorithm = document.getElementById("cpu-algo").value;
    const quantum = Number(document.getElementById("cpu-quantum").value);
    const res = await apiCall("/api/cpu", "POST", { processes, algorithm, quantum });

    const m = res.metrics;
    renderKPIs("cpu-kpis", [
      { label: "Avg Waiting", value: m.avg_waiting_time },
      { label: "Avg Turnaround", value: m.avg_turnaround_time },
      { label: "Avg Response", value: m.avg_response_time },
      { label: "CPU Utilization", value: `${m.cpu_utilization_pct}%` },
      { label: "Context Switches", value: m.context_switches }
    ]);
    renderGantt(res.gantt);

    document.getElementById("cpu-results-table").innerHTML = `
      <table>
        <thead><tr><th>PID</th><th>Arr</th><th>Burst</th><th>Comp</th><th>TAT</th><th>Wait</th><th>Resp</th></tr></thead>
        <tbody>
          ${res.processes.map(r => `
            <tr><td><strong>${r.pid}</strong></td><td>${r.arrival}</td><td>${r.burst}</td><td>${r.completion}</td><td>${r.turnaround}</td><td>${r.waiting}</td><td>${r.response}</td></tr>
          `).join("")}
        </tbody>
      </table>
    `;
  } catch (err) {
    showAlert(err.message);
  }
}

async function compareCPU() {
  try {
    const processes = readProcessesFromTable();
    const quantum = Number(document.getElementById("cpu-quantum").value);
    const res = await apiCall("/api/cpu/compare", "POST", { processes, quantum });
    renderSimpleBarChart(
      "cpu-compare-chart",
      "Average Waiting Time by Algorithm",
      res.comparison.map(r => r.algorithm),
      res.comparison.map(r => r.avg_waiting_time),
      "u"
    );
  } catch (err) {
    showAlert(err.message);
  }
}

// --- Memory ---
function parseNumberList(str) {
  return str.split(",").map(s => s.trim()).filter(Boolean).map(Number);
}

async function runMemory() {
  try {
    const pages = parseNumberList(document.getElementById("mem-pages").value);
    const frames = Number(document.getElementById("mem-frames").value);
    const algorithm = document.getElementById("mem-algo").value;
    const res = await apiCall("/api/memory", "POST", { pages, frames, algorithm });

    renderKPIs("mem-kpis", [
      { label: "Page Faults", value: res.page_faults },
      { label: "Page Hits", value: res.page_hits },
      { label: "Fault Rate", value: `${res.fault_rate_pct}%` },
      { label: "Hit Ratio", value: `${res.hit_ratio_pct}%` }
    ]);

    document.getElementById("mem-steps-table").innerHTML = `
      <table>
        <thead><tr><th>Step</th><th>Page</th><th>Status</th><th>Evicted</th><th>Frames</th></tr></thead>
        <tbody>
          ${res.steps.map(s => `
            <tr>
              <td>${s.step}</td>
              <td><strong>${s.page}</strong></td>
              <td><span class="badge ${s.status === "HIT" ? "badge-hit" : "badge-fault"}">${s.status}</span></td>
              <td>${s.evicted === null ? "-" : s.evicted}</td>
              <td>[${s.frames.map(f => f === null ? "-" : f).join(", ")}]</td>
            </tr>
          `).join("")}
        </tbody>
      </table>
    `;
  } catch (err) {
    showAlert(err.message);
  }
}

async function compareMemory() {
  try {
    const pages = parseNumberList(document.getElementById("mem-pages").value);
    const frames = Number(document.getElementById("mem-frames").value);
    const res = await apiCall("/api/memory/compare", "POST", { pages, frames });
    renderSimpleBarChart(
      "mem-compare-chart",
      "Page Faults by Replacement Algorithm",
      res.comparison.map(r => r.algorithm),
      res.comparison.map(r => r.page_faults),
      " faults"
    );
  } catch (err) {
    showAlert(err.message);
  }
}

async function runPartition() {
  try {
    const blocks = parseNumberList(document.getElementById("part-blocks").value);
    const process_sizes = parseNumberList(document.getElementById("part-procs").value);
    const strategy = document.getElementById("part-strategy").value;
    const res = await apiCall("/api/memory/partition", "POST", { blocks, process_sizes, strategy });

    document.getElementById("part-results").innerHTML = `
      <table>
        <thead><tr><th>Process</th><th>Size (KB)</th><th>Status</th><th>Block #</th><th>Remaining Free (KB)</th></tr></thead>
        <tbody>
          ${res.allocations.map(a => `
            <tr>
              <td><strong>${a.process}</strong></td>
              <td>${a.size}</td>
              <td><span class="badge ${a.allocated ? "badge-hit" : "badge-fault"}">${a.allocated ? "ALLOCATED" : "WAIT"}</span></td>
              <td>${a.block_index ?? "-"}</td>
              <td>${a.remaining_in_block ?? "-"}</td>
            </tr>
          `).join("")}
        </tbody>
      </table>
    `;
  } catch (err) {
    showAlert(err.message);
  }
}

// --- Deadlock ---
async function runBanker() {
  try {
    const available = JSON.parse(document.getElementById("banker-avail").value);
    const allocation = JSON.parse(document.getElementById("banker-alloc").value);
    const max = JSON.parse(document.getElementById("banker-max").value);
    const reqPidRaw = document.getElementById("banker-req-pid").value.trim();
    const reqVecRaw = document.getElementById("banker-req-vec").value.trim();

    const payload = { available, allocation, max };
    if (reqPidRaw !== "" && reqVecRaw !== "") {
      payload.request_pid = Number(reqPidRaw);
      payload.request_vector = JSON.parse(reqVecRaw);
    }

    const res = await apiCall("/api/deadlock", "POST", payload);
    const statusBox = document.getElementById("banker-status");
    const reqNote = res.request_evaluation ? `<p><strong>Request Result:</strong> ${res.request_evaluation.reason}</p>` : "";
    statusBox.innerHTML = `
      <div class="alert ${res.is_safe ? "alert-info" : "alert-error"}">
        <strong>System State: ${res.is_safe ? "SAFE" : "UNSAFE (Deadlock Risk)"}</strong><br/>
        ${res.is_safe ? `Safe Sequence: ${res.safe_sequence.join(" → ")}` : "No complete safe execution sequence exists."}
      </div>
      ${reqNote}
    `;

    document.getElementById("banker-need").innerHTML = `
      <table>
        <thead><tr><th>Process</th>${res.available.map((_, j) => `<th>R${j}</th>`).join("")}</tr></thead>
        <tbody>
          ${res.need_matrix.map((row, i) => `<tr><td><strong>P${i}</strong></td>${row.map(v => `<td>${v}</td>`).join("")}</tr>`).join("")}
        </tbody>
      </table>
    `;

    document.getElementById("banker-trace").innerHTML = `
      <table>
        <thead><tr><th>Step</th><th>Process</th><th>Need</th><th>Work Before</th><th>Work After</th></tr></thead>
        <tbody>
          ${res.trace.map(t => `
            <tr><td>${t.step}</td><td><strong>${t.process}</strong></td><td>[${t.need.join(", ")}]</td><td>[${t.work_before.join(", ")}]</td><td>[${t.work_after.join(", ")}]</td></tr>
          `).join("")}
        </tbody>
      </table>
    `;
  } catch (err) {
    showAlert(err.message);
  }
}

// --- Disk ---
function renderDiskPath(sequence, diskSize) {
  const el = document.getElementById("disk-path-viz");
  const w = 480;
  const h = 40 + sequence.length * 26;
  const padX = 24;
  const usableW = w - padX * 2;
  const maxC = Math.max(diskSize - 1, 1);

  const pts = sequence.map((cyl, idx) => {
    const x = padX + (cyl / maxC) * usableW;
    const y = 26 + idx * 24;
    return { x, y, cyl };
  });

  const polyline = pts.map(p => `${p.x},${p.y}`).join(" ");
  const circles = pts.map(p => `
    <circle cx="${p.x}" cy="${p.y}" r="4.5" fill="#fbbf24" />
    <text x="${p.x + 8}" y="${p.y + 4}" fill="#f1f5f9" font-size="11">${p.cyl}</text>
  `).join("");

  el.innerHTML = `
    <svg width="100%" viewBox="0 0 ${w} ${h}">
      <text x="12" y="16" fill="#94a3b8" font-size="12" font-weight="700">Disk Head Seek Path (0 to ${diskSize - 1})</text>
      <polyline fill="none" stroke="#38bdf8" stroke-width="2" points="${polyline}" />
      ${circles}
    </svg>
  `;
}

async function runDisk() {
  try {
    const requests = parseNumberList(document.getElementById("disk-reqs").value);
    const head = Number(document.getElementById("disk-head").value);
    const disk_size = Number(document.getElementById("disk-size").value);
    const direction = document.getElementById("disk-dir").value;
    const algorithm = document.getElementById("disk-algo").value;
    const res = await apiCall("/api/disk", "POST", { requests, head, disk_size, direction, algorithm });

    renderKPIs("disk-kpis", [
      { label: "Total Head Movement", value: `${res.total_head_movement} cyl` },
      { label: "Avg Seek Distance", value: `${res.avg_seek_distance} cyl` },
      { label: "Requests Served", value: requests.length },
      { label: "Algorithm", value: res.algorithm }
    ]);
    renderDiskPath(res.sequence, res.disk_size);
  } catch (err) {
    showAlert(err.message);
  }
}

async function compareDisk() {
  try {
    const requests = parseNumberList(document.getElementById("disk-reqs").value);
    const head = Number(document.getElementById("disk-head").value);
    const disk_size = Number(document.getElementById("disk-size").value);
    const direction = document.getElementById("disk-dir").value;
    const res = await apiCall("/api/disk/compare", "POST", { requests, head, disk_size, direction });
    renderSimpleBarChart(
      "disk-compare-chart",
      "Total Head Movement by Algorithm",
      res.comparison.map(r => r.algorithm),
      res.comparison.map(r => r.total_head_movement),
      " cyl"
    );
  } catch (err) {
    showAlert(err.message);
  }
}

// --- Logs ---
async function loadLogs() {
  try {
    const res = await apiCall("/api/logs");
    document.getElementById("logs-table").innerHTML = `
      <table>
        <thead><tr><th>Timestamp</th><th>Module</th><th>Status</th><th>Action</th><th>Details</th></tr></thead>
        <tbody>
          ${res.logs.map(l => `
            <tr>
              <td>${l.timestamp}</td>
              <td><strong>${l.module}</strong></td>
              <td><span class="badge ${l.status === "ERROR" ? "badge-fault" : l.status === "WARNING" ? "badge-warn" : "badge-hit"}">${l.status}</span></td>
              <td>${l.action}</td>
              <td>${l.detail}</td>
            </tr>
          `).join("")}
        </tbody>
      </table>
    `;
  } catch (err) {
    showAlert(err.message);
  }
}

async function loadDefaults() {
  try {
    const data = await apiCall("/api/datasets");
    const tbody = document.querySelector("#cpu-input-table tbody");
    tbody.innerHTML = "";
    data.processes.processes.forEach(p => addProcessRow(p));
    document.getElementById("cpu-quantum").value = data.processes.quantum || 3;

    document.getElementById("mem-pages").value = data.memory.pages.join(", ");
    document.getElementById("mem-frames").value = data.memory.frames;
    document.getElementById("part-blocks").value = data.memory.blocks.join(", ");
    document.getElementById("part-procs").value = data.memory.process_sizes.join(", ");

    document.getElementById("banker-avail").value = JSON.stringify(data.banker.available);
    document.getElementById("banker-alloc").value = JSON.stringify(data.banker.allocation);
    document.getElementById("banker-max").value = JSON.stringify(data.banker.max);

    document.getElementById("disk-reqs").value = data.disk.requests.join(", ");
    document.getElementById("disk-head").value = data.disk.head;
    document.getElementById("disk-size").value = data.disk.disk_size;
    document.getElementById("disk-dir").value = data.disk.direction;

    await Promise.all([runCPU(), compareCPU(), runMemory(), compareMemory(), runPartition(), runBanker(), runDisk(), compareDisk()]);
  } catch (err) {
    showAlert(err.message);
  }
}

// Event bindings
document.getElementById("btn-refresh-telemetry").addEventListener("click", loadTelemetry);
document.getElementById("btn-run-full-analysis").addEventListener("click", runFullAnalysis);
document.getElementById("btn-load-defaults").addEventListener("click", loadDefaults);
document.getElementById("btn-add-proc").addEventListener("click", () => addProcessRow());
document.getElementById("btn-run-cpu").addEventListener("click", runCPU);
document.getElementById("btn-compare-cpu").addEventListener("click", compareCPU);
document.getElementById("btn-run-mem").addEventListener("click", runMemory);
document.getElementById("btn-compare-mem").addEventListener("click", compareMemory);
document.getElementById("btn-run-part").addEventListener("click", runPartition);
document.getElementById("btn-run-banker").addEventListener("click", runBanker);
document.getElementById("btn-run-disk").addEventListener("click", runDisk);
document.getElementById("btn-compare-disk").addEventListener("click", compareDisk);
document.getElementById("btn-refresh-logs").addEventListener("click", loadLogs);
document.getElementById("btn-clear-logs").addEventListener("click", async () => {
  await apiCall("/api/logs/clear", "POST", {});
  loadLogs();
});
document.getElementById("btn-run-benchmarks").addEventListener("click", async () => {
  try {
    const res = await apiCall("/api/bash/benchmarks", "POST", {});
    showAlert(`Bash benchmark finished! Output saved to ${res.output_dir}`, "info");
    runFullAnalysis();
  } catch (err) {
    showAlert(err.message);
  }
});

// Init
window.addEventListener("DOMContentLoaded", async () => {
  await loadTelemetry();
  await loadDefaults();
  await runFullAnalysis();
});
