# 📖 SRE Production Incident Runbook

This runbook outlines operational procedures for the DevOps-God platform.

---

## 🚨 Incident Response Workflows

### 1. Pod OOMKilled (Exit Code 137)
- **Detection:** Prometheus alert `PodOOMKilledImminent` or `OOMKilled` event.
- **Autonomous Remediation:**
  ```bash
  python -m cli.main heal --service order-service
  ```
- **Manual Verification:**
  ```bash
  python -m cli.main status
  ```

### 2. High 5xx Error Rate / CrashLoopBackOff
- **Detection:** SLO Error Budget Burn Rate > 14x.
- **Remediation:**
  - Automated canary rollback to last known good git commit.
  - Verification of upstream Envoy / Ingress latency.

### 3. Running Chaos Resilience Gauntlet
```bash
# Inject 800ms latency spike
python -m cli.main chaos --target payment-service --type latency_spike

# Inject memory saturation
python -m cli.main chaos --target order-service --type oom_killed
```

### 4. Running Pre-flight DevSecOps & FinOps Audit
```bash
# DevSecOps & SBOM Audit
python -m cli.main audit

# FinOps Rightsizing
python -m cli.main cost
```
