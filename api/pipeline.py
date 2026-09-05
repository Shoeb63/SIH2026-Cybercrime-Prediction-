"""
Prediction Pipeline — SIH26184

Single entry point that takes a RAW complaint (Section 5.1 shape from the
PRD) and runs it through the full pipeline:
    feature building -> location model -> time model -> mule network
    lookup -> SHAP explanation -> final JSON (Section 3 shape from the PRD)

This is exactly what the FastAPI /predict endpoint (Step 9) will call.
Keeping this as a standalone, importable function means the API layer
stays thin — it just handles HTTP, this file does the actual work.
"""

import pandas as pd
import numpy as np
import joblib
import shap
import uuid
from pathlib import Path
from datetime import datetime

from explainability import build_location_explanation, build_time_explanation

# Project root = one level up from this script (api/pipeline.py -> sih26184/)
BASE_DIR = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# Load all artifacts ONCE at import time (models, encoders, graph)
# ---------------------------------------------------------------------------
_bundle = joblib.load(BASE_DIR / "models" / "label_encoders.joblib")
FEATURE_COLUMNS = _bundle["feature_columns"]
ENCODERS = _bundle["encoders"]

LOC_MODEL = joblib.load(BASE_DIR / "models" / "location_classifier.joblib")
TIME_MODEL = joblib.load(BASE_DIR / "models" / "time_regressor.joblib")
MULE_BUNDLE = joblib.load(BASE_DIR / "models" / "mule_network.joblib")
MULE_RISK_TABLE = MULE_BUNDLE["risk_table"]

LOC_EXPLAINER = shap.TreeExplainer(LOC_MODEL)
TIME_EXPLAINER = shap.TreeExplainer(TIME_MODEL)

# Hotspot name -> representative lat/lng, built once from training data
_processed = pd.read_csv(BASE_DIR / "data" / "processed_features.csv")
HOTSPOT_COORDS = (
    _processed.groupby("withdrawal_hotspot_name")[["withdrawal_lat", "withdrawal_lng"]]
    .mean()
    .to_dict(orient="index")
)


def _safe_encode(column, value):
    """
    Encodes a categorical value using the training-time LabelEncoder.
    Falls back to the most common training class if an unseen value
    arrives at prediction time (e.g. a new city not seen during training).
    """
    le = ENCODERS[column]
    if value in le.classes_:
        return le.transform([value])[0]
    # unseen category -> fall back to first known class (documented behavior)
    return 0


def _amount_bucket(a):
    if a < 10000:
        return "low"
    elif a < 100000:
        return "medium"
    elif a < 500000:
        return "high"
    else:
        return "very_high"


def build_features(raw_complaint: dict) -> pd.DataFrame:
    """Transforms a raw complaint dict into the exact feature row used in training."""
    ts = pd.to_datetime(raw_complaint["timestamp"])

    amount = float(raw_complaint["amount"])
    fraud_type = raw_complaint["fraud_type"]
    channel = raw_complaint["channel"]
    victim_city = raw_complaint.get("victim_location", "Unknown")

    row = {
        "hour_of_day": ts.hour,
        "day_of_week": ts.dayofweek,
        "is_weekend": int(ts.dayofweek >= 5),
        "is_night": int(ts.hour >= 22 or ts.hour <= 5),
        "amount": amount,
        "amount_log": np.log1p(amount),
        "fraud_type_enc": _safe_encode("fraud_type", fraud_type),
        "channel_enc": _safe_encode("channel", channel),
        "victim_city_enc": _safe_encode("victim_city", victim_city),
        "amount_bucket_enc": _safe_encode("amount_bucket", _amount_bucket(amount)),
        "prior_account_reuse_count": MULE_RISK_TABLE.get(
            raw_complaint.get("destination_account", ""), {}
        ).get("prior_case_count", 0),
        "is_known_mule_signal": int(
            MULE_RISK_TABLE.get(raw_complaint.get("destination_account", ""), {}).get(
                "is_known_mule", False
            )
        ),
    }
    return pd.DataFrame([row])[FEATURE_COLUMNS]


def process_complaint(raw_complaint: dict) -> dict:
    """
    Main pipeline entry point.

    Input  : raw complaint dict (PRD Section 5.1 shape)
    Output : prediction dict (PRD Section 3 shape, plus an `explanation`
             field with human-readable reasoning — additive, doesn't
             break the agreed contract)
    """
    X = build_features(raw_complaint)

    # --- Location prediction ---
    pred_class = LOC_MODEL.predict(X)[0]
    pred_proba = LOC_MODEL.predict_proba(X)[0]
    confidence = float(pred_proba[pred_class])
    hotspot_name = ENCODERS["withdrawal_hotspot_name"].inverse_transform([pred_class])[0]
    coords = HOTSPOT_COORDS.get(hotspot_name, {"withdrawal_lat": None, "withdrawal_lng": None})

    loc_shap_raw = LOC_EXPLAINER.shap_values(X)
    if isinstance(loc_shap_raw, list):
        class_shap = loc_shap_raw[pred_class][0]
    else:
        class_shap = loc_shap_raw[0, :, pred_class]
    loc_explanation = build_location_explanation(class_shap, FEATURE_COLUMNS, X.iloc[0], confidence)

    # --- Top-3 alternate locations (additive — backs the "top-3 accuracy"
    #     claim made in the pitch: don't just show one guess, show the
    #     ranked shortlist so an officer can see the runners-up too) ---
    top3_idx = pred_proba.argsort()[::-1][:3]
    alternate_locations = []
    for idx in top3_idx:
        name = ENCODERS["withdrawal_hotspot_name"].inverse_transform([idx])[0]
        c = HOTSPOT_COORDS.get(name, {"withdrawal_lat": None, "withdrawal_lng": None})
        alternate_locations.append({
            "name": name,
            "lat": round(c["withdrawal_lat"], 6) if c["withdrawal_lat"] else None,
            "lng": round(c["withdrawal_lng"], 6) if c["withdrawal_lng"] else None,
            "confidence_score": round(float(pred_proba[idx]), 3),
        })

    # --- Time prediction ---
    pred_time = float(TIME_MODEL.predict(X)[0])
    time_shap = TIME_EXPLAINER.shap_values(X)[0]
    time_explanation = build_time_explanation(time_shap, FEATURE_COLUMNS, X.iloc[0])

    # --- Mule network lookup ---
    dest_account = raw_complaint.get("destination_account", "")
    mule_info = MULE_RISK_TABLE.get(dest_account, {
        "is_known_mule": False, "prior_case_count": 0,
        "distinct_hotspots_used": 1, "network_risk_score": 0.0,
    })

    # --- Assemble final PRD-contract output ---
    case_id = raw_complaint.get("complaint_id") or f"C{uuid.uuid4().hex[:8].upper()}"

    return {
        "case_id": case_id,
        "complaint_timestamp": pd.to_datetime(raw_complaint["timestamp"]).isoformat(),
        "predicted_location": {
            "name": hotspot_name,
            "lat": round(coords["withdrawal_lat"], 6) if coords["withdrawal_lat"] else None,
            "lng": round(coords["withdrawal_lng"], 6) if coords["withdrawal_lng"] else None,
        },
        "time_left_minutes": max(0, round(pred_time)),
        "amount": int(raw_complaint["amount"]),
        "confidence_score": round(confidence, 3),
        "mule_reuse_flag": bool(mule_info["is_known_mule"]),
        "fraud_type": raw_complaint["fraud_type"],
        "alternate_locations": alternate_locations,
        "explanation": {
            "location_reasoning": loc_explanation,
            "time_reasoning": time_explanation,
            "mule_network": {
                "prior_case_count": mule_info["prior_case_count"],
                "distinct_hotspots_used": mule_info["distinct_hotspots_used"],
                "network_risk_score": mule_info["network_risk_score"],
            },
        },
    }


# ---------------------------------------------------------------------------
# Demo / self-test
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import json

    test_complaints = [
        {
            "complaint_id": "raw_TEST1",
            "timestamp": "2026-08-30T14:22:00",
            "fraud_type": "UPI_phishing",
            "amount": 420000,
            "victim_location": "Lucknow",
            "destination_account": "ACC900007",  # known high-risk mule from Step 6
            "channel": "WhatsApp",
        },
        {
            "complaint_id": "raw_TEST2",
            "timestamp": "2026-08-30T02:10:00",
            "fraud_type": "loan_app_fraud",
            "amount": 8000,
            "victim_location": "Raebareli",
            "destination_account": "ACC500999",  # unseen/new account
            "channel": "SMS",
        },
    ]

    for c in test_complaints:
        result = process_complaint(c)
        print(json.dumps(result, indent=2))
        print()
