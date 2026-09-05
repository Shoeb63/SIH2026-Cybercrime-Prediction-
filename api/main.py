"""
FastAPI Service — SIH26184 ML Prediction Engine

Exposes the prediction pipeline (Step 8) over HTTP so the friend's
Priority Engine / Dashboard can call it directly. Endpoint shapes match
Sections 5 and 3 of the PRD exactly.

Run locally with:
    uvicorn main:app --reload --port 8000

Then test with:
    curl -X POST http://localhost:8000/predict -H "Content-Type: application/json" -d '{...}'
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional
import traceback

from pipeline import process_complaint

app = FastAPI(
    title="SIH26184 — Cybercrime Withdrawal Prediction Engine",
    description="Predicts likely cash-withdrawal location and time window for cybercrime complaints.",
    version="1.0.0",
)

# Allows the local React dashboard (Vite dev server / static build) to call
# this API directly from the browser during development and demos.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Request / response schemas (mirrors PRD Section 5.1 input contract)
# ---------------------------------------------------------------------------
class RawComplaint(BaseModel):
    complaint_id: Optional[str] = Field(None, description="Optional client-side complaint id")
    timestamp: str = Field(..., description="ISO 8601 timestamp, e.g. 2026-08-30T14:22:00")
    fraud_type: str = Field(..., description="e.g. UPI_phishing, loan_app_fraud, investment_scam")
    amount: float = Field(..., gt=0, description="Fraud amount in rupees")
    victim_location: str = Field(..., description="Victim's city")
    destination_account: str = Field(..., description="Destination account/wallet id")
    channel: str = Field(..., description="e.g. WhatsApp, Call, SMS, Email, Fake_website")

    class Config:
        json_schema_extra = {
            "example": {
                "complaint_id": "raw_1029",
                "timestamp": "2026-08-30T14:22:00",
                "fraud_type": "UPI_phishing",
                "amount": 420000,
                "victim_location": "Lucknow",
                "destination_account": "ACC998211",
                "channel": "WhatsApp",
            }
        }


class BatchRequest(BaseModel):
    complaints: List[RawComplaint]


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------
@app.get("/health")
def health():
    return {"status": "ok", "service": "SIH26184-prediction-engine"}


@app.post("/predict")
def predict(complaint: RawComplaint):
    try:
        result = process_complaint(complaint.model_dump())
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


@app.post("/predict/batch")
def predict_batch(batch: BatchRequest):
    results = []
    errors = []
    for c in batch.complaints:
        try:
            results.append(process_complaint(c.model_dump()))
        except Exception as e:
            errors.append({"complaint_id": c.complaint_id, "error": str(e)})

    return {"predictions": results, "errors": errors, "count": len(results)}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
