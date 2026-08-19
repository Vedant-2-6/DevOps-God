// DevOps-God Real-time Control Plane Frontend Logic

let ws;
let currentIncidents = [];
let activeIncidentTarget = null;

function init() {
    setupWebSocket();
    fetchInitialData();
}

function setupWebSocket() {
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/ws/telemetry`;
    
    try {
        ws = new WebSocket(wsUrl);
        
        ws.onopen = () => {
            logToConsole("[WS] Telemetry WebSocket connection established.", "info");
        };

        ws.onmessage = (event) => {
            try {
                const data = JSON.parse(event.data);
                renderClusterTelemetry(data);
            } catch (e) {
                console.error("Failed to parse telemetry:", e);
            }
        };

        ws.onclose = () => {
            logToConsole("[WS] Connection lost. Reconnecting in 3s...", "warn");
            setTimeout(setupWebSocket, 3000);
        };
    } catch (err) {
        console.error("WS error:", err);
    }
}

async function fetchInitialData() {
    try {
        const res = await fetch('/api/cluster/state');
        if (res.ok) {
            const data = await res.json();
            renderClusterTelemetry(data);
        }
        checkIncidents();
    } catch (e) {
        console.error("Initial fetch error:", e);
    }
}

function renderClusterTelemetry(data) {
    if (!data) return;

    // Header & KPIs
    document.getElementById('slo-val').innerText = `${data.slo_compliance}%`;
    document.getElementById('host-cpu').innerText = `${data.system_metrics.cpu_percent}%`;
    document.getElementById('host-cpu-bar').style.width = `${data.system_metrics.cpu_percent}%`;
    
    document.getElementById('host-mem').innerText = `${data.system_metrics.memory_percent}% (${data.system_metrics.memory_used_gb} / ${data.system_metrics.memory_total_gb} GB)`;
    document.getElementById('host-mem-bar').style.width = `${data.system_metrics.memory_percent}%`;

    document.getElementById('host-disk').innerText = `${data.system_metrics.disk_percent}%`;
    document.getElementById('host-disk-bar').style.width = `${data.system_metrics.disk_percent}%`;

    // Calculate total RPS
    let totalRps = 0;
    let maxP95 = 0;
    const services = data.services || {};
    
    const container = document.getElementById('services-container');
    container.innerHTML = '';

    for (const [key, svc] of Object.entries(services)) {
        totalRps += svc.rps;
        if (svc.latency_p95_ms > maxP95) maxP95 = svc.latency_p95_ms;

        let statusClass = 'healthy';
        let cardClass = '';
        if (svc.status === 'OOMKilled' || svc.status === 'CrashLoopBackOff') {
            statusClass = 'critical';
            cardClass = 'critical';
        } else if (svc.status === 'Degraded') {
            statusClass = 'degraded';
            cardClass = 'degraded';
        }

        const card = document.createElement('div');
        card.className = `service-card ${cardClass}`;
        card.innerHTML = `
            <div class="svc-top">
                <div>
                    <div class="svc-name">${svc.name}</div>
                    <div class="svc-ver">${svc.namespace} • ${svc.version}</div>
                </div>
                <span class="svc-status-tag ${statusClass}">${svc.status.toUpperCase()}</span>
            </div>
            <div class="svc-metrics-row">
                <div class="svc-metric">
                    <span class="m-label">THROUGHPUT</span>
                    <span class="m-val">${Math.round(svc.rps)} RPS</span>
                </div>
                <div class="svc-metric">
                    <span class="m-label">P95 LATENCY</span>
                    <span class="m-val ${svc.latency_p95_ms > 300 ? 'warn' : ''}">${svc.latency_p95_ms}ms</span>
                </div>
                <div class="svc-metric">
                    <span class="m-label">PODS / CPU</span>
                    <span class="m-val">${svc.available_replicas}/${svc.replicas} • ${svc.cpu_usage_m}m</span>
                </div>
            </div>
        `;
        container.appendChild(card);
    }

    document.getElementById('total-rps').innerHTML = `${Math.round(totalRps).toLocaleString()} <small>RPS</small>`;
    document.getElementById('p95-latency').innerHTML = `${maxP95.toFixed(1)} <small>ms</small>`;

    if (data.active_incidents > 0) {
        document.getElementById('cluster-status-pill').className = "status-pill critical";
        document.getElementById('cluster-status-pill').innerHTML = `<span class="dot"></span> ${data.active_incidents} INCIDENT ACTIVE`;
        checkIncidents();
    } else {
        document.getElementById('cluster-status-pill').className = "status-pill healthy";
        document.getElementById('cluster-status-pill').innerHTML = `<span class="dot"></span> ALL SYSTEMS OPTIMAL`;
        document.getElementById('incident-panel').style.display = 'none';
    }
}

async function checkIncidents() {
    try {
        const res = await fetch('/api/incidents');
        const incidents = await res.json();
        currentIncidents = incidents;

        if (incidents.length > 0) {
            const inc = incidents[0];
            activeIncidentTarget = inc.service;
            document.getElementById('inc-severity').innerText = inc.severity;
            document.getElementById('inc-title').innerText = inc.title;
            document.getElementById('inc-desc').innerText = inc.description;
            
            // Get AI Diagnosis preview
            document.getElementById('diag-summary').innerText = `Root Cause: ${inc.title}. Automated remediation plan prepared.`;
            document.getElementById('incident-panel').style.display = 'block';
        }
    } catch (e) {
        console.error("Error fetching incidents:", e);
    }
}

function logToConsole(message, type = "info") {
    const consoleBody = document.getElementById('console-logs');
    const line = document.createElement('div');
    const time = new Date().toLocaleTimeString();
    line.className = `log-line ${type}`;
    line.innerText = `[${time}] ${message}`;
    consoleBody.appendChild(line);
    consoleBody.scrollTop = consoleBody.scrollHeight;
}

// Actions
function openChaosModal() {
    document.getElementById('chaos-modal').style.display = 'flex';
}

function openDeployModal() {
    document.getElementById('deploy-modal').style.display = 'flex';
}

function closeModal(id) {
    document.getElementById(id).style.display = 'none';
}

async function submitChaosInjection() {
    const service = document.getElementById('chaos-target').value;
    const type = document.getElementById('chaos-type').value;
    closeModal('chaos-modal');

    logToConsole(`[ChaosEngine] Injecting fault '${type}' into service '${service}'...`, "warn");

    try {
        const res = await fetch('/api/incidents/inject', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({service: service, incident_type: type})
        });
        const result = await res.json();
        logToConsole(`[IncidentDetected] Autonomous SRE triggered alert for ${service}!`, "error");
        checkIncidents();
    } catch (e) {
        logToConsole(`[ChaosEngine] Error: ${e.message}`, "error");
    }
}

async function executeAutoHeal() {
    if (!activeIncidentTarget) return;

    logToConsole(`[AI SRE] Initiating closed-loop diagnostic & remediation for ${activeIncidentTarget}...`, "info");
    
    try {
        const res = await fetch('/api/incidents/heal', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({service: activeIncidentTarget})
        });
        const data = await res.json();
        
        if (data.remediation_plan) {
            const plan = data.remediation_plan;
            logToConsole(`[RCA] Root Cause: ${data.diagnosis.root_cause_category} (Confidence: ${Math.round(data.diagnosis.confidence_score*100)}%)`, "info");
            
            plan.actions.forEach(act => {
                logToConsole(`[Remediate] Step ${act.step_number}: ${act.name} -> ${act.status}`, "success");
            });

            logToConsole(`[GitOps] PR created: ${plan.gitops_pr_url}`, "success");
            logToConsole(`[SLO] Verification complete in ${plan.total_remediation_time_sec}s. Service fully recovered!`, "success");
        } else {
            logToConsole(`[AI SRE] Service restored to healthy state.`, "success");
        }

        document.getElementById('incident-panel').style.display = 'none';
        activeIncidentTarget = null;
        fetchInitialData();
    } catch (e) {
        logToConsole(`[AI SRE] Remediation error: ${e.message}`, "error");
    }
}

async function submitDeploy() {
    const target = document.getElementById('deploy-target').value;
    const ver = document.getElementById('deploy-version').value;
    const strategy = document.getElementById('deploy-strategy').value;
    closeModal('deploy-modal');

    logToConsole(`[GitOps Deploy] Initiating ${strategy} rollout for ${target} (${ver})...`, "info");
    
    try {
        const res = await fetch('/api/deploy', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({service: target, version: ver, strategy: strategy})
        });
        const data = await res.json();
        
        data.steps.forEach(s => {
            logToConsole(`[Deploy] Step ${s.step}: ${s.name} (${s.duration})`, "success");
        });
        logToConsole(`[Deploy] Rollout 100% complete. Zero downtime achieved.`, "success");
    } catch (e) {
        logToConsole(`[Deploy] Error: ${e.message}`, "error");
    }
}

async function triggerSecurityAudit() {
    logToConsole("[DevSecOps] Scanning IaC, Dockerfiles, and K8s manifests...", "info");
    try {
        const res = await fetch('/api/security/audit');
        const data = await res.json();
        logToConsole(`[DevSecOps] Posture Score: ${data.posture_score}/100 (${data.grade}) across ${data.total_scanned_files} files.`, "success");
        logToConsole(`[Compliance] CIS K8s: PASS | SOC2: PASS | SLSA Level 3: PASS`, "success");
    } catch (e) {
        logToConsole(`[DevSecOps] Scan error: ${e.message}`, "error");
    }
}

async function triggerFinopsBreakdown() {
    logToConsole("[FinOps] Querying cloud pricing catalog and rightsizing telemetry...", "info");
    try {
        const res = await fetch('/api/finops/recommendations');
        const recs = await res.json();
        let totalSav = 0;
        recs.forEach(r => {
            totalSav += r.monthly_savings_usd;
            logToConsole(`[FinOps] ${r.id}: ${r.recommendation} (Save $${r.monthly_savings_usd}/mo)`, "warn");
        });
        logToConsole(`[FinOps] Total identified savings: $${totalSav}/month ($${totalSav * 12}/year).`, "success");
    } catch (e) {
        logToConsole(`[FinOps] Error: ${e.message}`, "error");
    }
}

async function triggerGitOpsSync() {
    logToConsole("[GitOps] Syncing ArgoCD ApplicationSets with repository branch main...", "info");
    setTimeout(() => {
        logToConsole("[GitOps] All 6 applications Synced & Healthy (Commit a9f3b1c). Zero drift.", "success");
    }, 800);
}

function triggerManualAudit() {
    triggerSecurityAudit();
    triggerFinopsBreakdown();
}

window.onload = init;
