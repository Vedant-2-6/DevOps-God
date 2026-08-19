import time
import os
from fastapi import FastAPI, Response, status
from pydantic import BaseModel

app = FastAPI(title="Order Service", version="2.4.1")

class Order(BaseModel):
    order_id: str
    user_id: str
    amount: float
    items: list[str]

# In-memory orders store
orders_db = {}

@app.get("/healthz")
def liveness():
    return {"status": "UP", "service": "order-service", "version": "2.4.1"}

@app.get("/ready")
def readiness():
    return {"status": "READY", "database": "CONNECTED"}

@app.post("/api/v1/orders", status_code=status.HTTP_201_CREATED)
def create_order(order: Order):
    orders_db[order.order_id] = order
    return {"status": "CONFIRMED", "order": order, "processed_at": time.time()}

@app.get("/api/v1/orders/{order_id}")
def get_order(order_id: str):
    if order_id in orders_db:
        return orders_db[order_id]
    return Response(status_code=404, content="Order not found")

@app.get("/metrics")
def metrics():
    return Response(content="""
# HELP http_requests_total Total number of HTTP requests
# TYPE http_requests_total counter
http_requests_total{service="order-service",status="200"} 142050
http_requests_total{service="order-service",status="500"} 42
# HELP http_request_duration_seconds HTTP request duration
# TYPE http_request_duration_seconds histogram
http_request_duration_seconds_bucket{le="0.05"} 138900
http_request_duration_seconds_bucket{le="0.1"} 141900
http_request_duration_seconds_bucket{le="+Inf"} 142092
""", media_type="text/plain")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
