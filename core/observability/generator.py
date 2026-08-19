from pathlib import Path
import json

class ObservabilityGenerator:
    def generate(self, project_name: str, target_dir: Path):
        """Generates OpenTelemetry and Grafana configurations."""
        # 1. OpenTelemetry Collector config
        otel_config = """receivers:
  otlp:
    protocols:
      grpc:
      http:

processors:
  batch:
    timeout: 1s
    send_batch_size: 1024

exporters:
  prometheus:
    endpoint: "0.0.0.0:8889"
  otlp/jaeger:
    endpoint: "jaeger-collector:4317"
    tls:
      insecure: true

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [batch]
      exporters: [otlp/jaeger]
    metrics:
      receivers: [otlp]
      processors: [batch]
      exporters: [prometheus]
"""
        (target_dir / "k8s" / "otel-collector.yaml").write_text(otel_config)

        # 2. Grafana Dashboard JSON
        (target_dir / "grafana").mkdir(exist_ok=True)
        dashboard = {
            "title": f"{project_name} - Golden Signals",
            "panels": [
                {
                    "title": "Request Rate (RPS)",
                    "type": "timeseries",
                    "targets": [{"expr": f"rate(http_requests_total{{job='{project_name}'}}[5m])"}]
                },
                {
                    "title": "Error Rate (5xx)",
                    "type": "timeseries",
                    "targets": [{"expr": f"rate(http_requests_total{{job='{project_name}', status=~'5..'}}[5m])"}]
                },
                {
                    "title": "P99 Latency (ms)",
                    "type": "timeseries",
                    "targets": [{"expr": f"histogram_quantile(0.99, rate(http_request_duration_seconds_bucket{{job='{project_name}'}}[5m])) * 1000"}]
                }
            ]
        }
        (target_dir / "grafana" / "dashboard.json").write_text(json.dumps(dashboard, indent=2))
        return 2  # files created
