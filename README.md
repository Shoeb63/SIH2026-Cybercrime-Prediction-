# SIH26184 — Cybercrime Withdrawal Prediction Engine

Predictive Analytics Framework for Cybercrime Complaints to Forecast Likely
Cash Withdrawal Locations (Ministry of Home Affairs — SIH 2026)

An ML system that predicts where and when cybercrime fraud money is likely
to be withdrawn, given a complaint — with a full working backend (models +
API) and a live dashboard to demo it.

---

## What This Predicts

For every incoming complaint:
1. **Location** — which of 15 known hotspot zones the withdrawal is most likely at, plus the top-3 ranked alternatives
2. **Time window** — the "Golden Hour" — how many minutes are left before likely cash-out
3. **Mule network risk** — has this destination account been used before, across how many locations
4. **Explanation** — a human-readable reason for each prediction (SHAP-based), not a black box

---

## Folder Structure

```
sih26184/
├── data/
│   ├── generate_dataset.py        # synthetic complaint data generator
│   ├── synthetic_complaints.csv   # generated dataset (4000 records)
│   └── processed_features.csv     # after feature engineering
├── notebooks/
│   ├── feature_engineering.py     # raw data -> model-ready features
│   ├── train_location_model.py    # DBSCAN + Random Forest classifier
│   ├── train_time_model.py        # Golden Hour regression model
│   └── build_mule_network.py      # NetworkX bipartite mule-risk graph
├── models/
│   ├── label_encoders.joblib      # saved encoders (reused by API)
│   ├── location_classifier.joblib
│   ├── time_regressor.joblib
│   └── mule_network.joblib
├── api/
│   ├── explainability.py          # SHAP -> human-readable reasoning
│   ├── pipeline.py                # combines everything: raw complaint -> full prediction
│   ├── main.py                    # FastAPI app (/predict, /predict/batch, /health)
│   └── integration_connector.py   # optional: push results to an external system
├── frontend/                      # React dashboard — live demo UI for the API
│   ├── src/
│   │   ├── pages/                 # Dashboard (prediction console) + Model Insights
│   │   └── components/            # form, countdown, map, risk card, explanation panel
│   └── README.md                  # frontend-specific run instructions
├── docs/                          # PPT, PDF explainer, and planning docs
├── requirements.txt                # Python deps (backend)
└── README.md
```

---

## How to Run

### 1. Backend (ML API)

```bash
pip install -r requirements.txt --break-system-packages

# Generate the dataset (only needed once, or to regenerate)
python3 data/generate_dataset.py

# Feature engineering
python3 notebooks/feature_engineering.py

# Train models
python3 notebooks/train_location_model.py
python3 notebooks/train_time_model.py
python3 notebooks/build_mule_network.py

# Start the API
cd api
uvicorn main:app --reload --port 8000
```

Test it directly:
```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{
    "complaint_id": "raw_1029",
    "timestamp": "2026-08-30T14:22:00",
    "fraud_type": "UPI_phishing",
    "amount": 420000,
    "victim_location": "Lucknow",
    "destination_account": "ACC998211",
    "channel": "WhatsApp"
  }'
```

Or open `http://localhost:8000/docs` for the interactive auto-generated API explorer.

### 2. Frontend (live dashboard)

In a second terminal, with the backend still running:

```bash
cd frontend
npm install
npm run dev
```

Open the URL Vite prints (usually `http://localhost:5173`). See
`frontend/README.md` for more (deployment, changing the API URL, etc.).

---

## API Response Shape

```json
{
  "case_id": "C4521",
  "complaint_timestamp": "2026-08-30T14:22:00Z",
  "predicted_location": { "name": "ATM_Sector62_Noida", "lat": 28.6273, "lng": 77.3733 },
  "time_left_minutes": 40,
  "amount": 420000,
  "confidence_score": 0.87,
  "mule_reuse_flag": true,
  "fraud_type": "UPI_phishing",
  "alternate_locations": [
    { "name": "ATM_Sector62_Noida", "lat": 28.6273, "lng": 77.3733, "confidence_score": 0.87 },
    { "name": "...", "lat": 0.0, "lng": 0.0, "confidence_score": 0.06 },
    { "name": "...", "lat": 0.0, "lng": 0.0, "confidence_score": 0.04 }
  ],
  "explanation": {
    "location_reasoning": "High confidence — driven mainly by victim's location and fraud amount.",
    "time_reasoning": "Time estimate driven mainly by ...",
    "mule_network": { "prior_case_count": 10, "distinct_hotspots_used": 8, "network_risk_score": 100 }
  }
}
```

---

## Model Performance (Honest Numbers)

| Model | Metric | Value | Baseline |
|---|---|---|---|
| Location classifier | Top-1 accuracy | 36.5% | 6.7% (random, 15 classes) |
| Location classifier | Top-3 accuracy | 61.5% | 20% (random) |
| Time regressor | MAE | 7.7 minutes | 10.7 min (predicting mean) |
| Time regressor | R² | 0.40 | — |
| Mule network | True-mule detection rate | 98.3% | — |

**Why not 90%+ accuracy:** This predicts human criminal behavior from a
handful of features — genuinely hard, and real systems don't hit that high
either. The design compensates by giving **top-3 ranked predictions +
confidence scores** rather than a single overconfident guess, and by being
explicit when confidence is low.

---

## Data Note

Real NCRP/I4C complaint-to-withdrawal data is confidential and not
publicly available. This module uses a synthetic dataset built on publicly
known patterns (fraud type distributions, amount ranges, realistic
time-to-cashout behavior) — documented fully in `data/generate_dataset.py`.

---

## Differentiators (vs. existing SIH 2024-style solutions)

1. Predicts a **time window**, not just a location ("Golden Hour" countdown)
2. **SHAP explainability** — every prediction comes with a reason
3. **Mule network detection** — flags accounts operating across multiple cities
4. Confidence-aware — surfaces top-3 predictions, not a single black-box guess
5. A live, judge-ready **dashboard** — not just a curl demo

---

## Docs

- `docs/SIH26184_Presentation.pptx` — 7-slide project deck
- `docs/SIH26184_5Slide_Explainer.pdf` — condensed 5-slide script matching the official SIH idea-submission categories, for talking through the project with teammates
