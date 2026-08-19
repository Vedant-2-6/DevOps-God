"""
Traffic Generator: Simulates realistic cloud-native traffic patterns and load testing.
"""
import random
import time
from typing import Dict, Any

class TrafficGenerator:
    def __init__(self):
        self.running = False
        self.rps_multiplier = 1.0

    def generate_synthetic_request(self, service: str) -> Dict[str, Any]:
        endpoints = {
            "order-service": ["/api/v1/orders", "/api/v1/checkout", "/api/v1/cart"],
            "payment-service": ["/api/v1/charge", "/api/v1/refund", "/api/v1/webhooks/stripe"],
            "notification-service": ["/api/v1/send-email", "/api/v1/push", "/api/v1/sms"],
            "api-gateway": ["/healthz", "/metrics", "/v1/auth/token"]
        }
        chosen_ep = random.choice(endpoints.get(service, ["/healthz"]))
        status_code = 200
        if random.random() < 0.02:
            status_code = random.choice([400, 404, 500, 503])

        return {
            "timestamp": time.time(),
            "service": service,
            "endpoint": chosen_ep,
            "status_code": status_code,
            "duration_ms": round(random.uniform(5.0, 45.0), 2)
        }
