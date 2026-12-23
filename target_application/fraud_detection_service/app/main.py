
from fastapi import FastAPI
from prometheus_fastapi_instrumentator import Instrumentator

from app import schemas, service


app = FastAPI(
    title="Fraud Detection Service",
    description="Rule-based fraud risk assessment for e-commerce orders",
    version="1.0.0"
)

# Prometheus metrics instrumentation
Instrumentator().instrument(app).expose(app)


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "fraud-detection"
    }


@app.post(
    "/fraud/check",
    response_model=schemas.FraudCheckResponse
)
def check_fraud(data: schemas.FraudCheckRequest):
    result = service.evaluate_fraud(data)

    return {
        "order_id": data.order_id,
        **result
    }
