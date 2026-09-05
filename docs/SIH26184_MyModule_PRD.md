# PRD — Cybercrime Withdrawal Intelligence Platform
## Module: ML Prediction Engine + API
### For PS: SIH26184 (Ministry of Home Affairs — Predictive Analytics Framework for Cybercrime Cash Withdrawal Locations)
### Owner: Shoeb (Person A)

---

## 1. Project Context

Two-module SIH project, integrated at the end.

- **You (Shoeb)** are building the **ML Prediction Engine** — this document. Given a cybercrime complaint, predict *where* (location) and *when* (Golden Hour time window) the fraud money is likely to be withdrawn, plus a confidence score and mule-network reuse flag.
- **Your friend** is building the **Priority Engine + Web Dashboard** — consumes your output, ranks active cases by urgency, and displays everything on a police-facing dashboard.

Your two modules are fully independent until the final integration step. Build and test your model + API entirely on your own mock/sample dataset. The friend's dashboard is already being built against a mock version of your exact output shape (Section 3) — so as long as you match that shape, integration is a single API call away.

---

## 2. What You Are Building

### 2.1 Data Layer
- Since real NCRP/I4C complaint data is confidential and won't be available, generate a **synthetic dataset** that mimics realistic cybercrime complaint patterns:
  - Complaint timestamp, fraud type (UPI phishing, loan app fraud, investment scam, etc.), amount, victim location, bank/wallet used, communication channel
  - Historical withdrawal patterns: which accounts/locations were used, time-gap between fraud and withdrawal
- Use public references for realistic distributions (fraud amount ranges, common withdrawal time-gaps) — cite these as assumptions in your report, since real data isn't accessible.
- Aim for at least 2,000–5,000 synthetic records with enough variation to make the model non-trivial.

### 2.2 Feature Engineering
Build features from each complaint that feed into prediction:
- Time-based: hour of day, day of week, time since complaint filed
- Amount-based: transaction amount, number of hops before cash-out
- Behavioral: fraud type, communication channel, victim demographic (if used)
- Network-based: does the destination account/wallet appear in prior complaint records (mule reuse signal)

### 2.3 Prediction Models (Two Sub-Tasks)

**A. Location Prediction**
- Cluster historical withdrawal points (DBSCAN or K-Means) to identify hotspot zones
- Classification model (Random Forest / XGBoost) to predict the most likely hotspot zone for a new complaint, based on features above
- Output: predicted location (lat/lng or named ATM/branch cluster) + confidence score

**B. "Golden Hour" Time-Window Prediction**
- Regression model predicting minutes remaining until likely withdrawal, based on historical time-gap patterns between complaint filing and cash-out
- Output: `time_left_minutes`

**C. Mule Network Reuse Detection**
- Simple lookup/graph check: has this account or a closely connected account appeared in prior fraud cases?
- Use NetworkX to build a lightweight account-relationship graph from synthetic transaction chains
- Output: `mule_reuse_flag` (boolean) — this feeds directly into the friend's Priority Engine as one of the four scoring factors

### 2.4 Explainability Layer
- Use SHAP values on the location/classification model to explain *why* a location or confidence score was produced
- This isn't just a nice-to-have — it's your core differentiator vs. existing SIH 2024 solutions (which used a plain Random Forest with no reasoning layer)
- Surface a short human-readable explanation string alongside the prediction (e.g., "High confidence due to matching time-of-day pattern and prior mule account activity")

---

## 3. THE INTEGRATION CONTRACT (Must Match Friend's PRD Exactly)

Your API's output for each processed complaint must be exactly this shape — this is what the friend's dashboard consumes:

```json
{
  "case_id": "C4521",
  "complaint_timestamp": "2026-08-30T14:22:00Z",
  "predicted_location": {
    "name": "ATM_Sector62_Noida",
    "lat": 28.6273,
    "lng": 77.3733
  },
  "time_left_minutes": 40,
  "amount": 420000,
  "confidence_score": 0.87,
  "mule_reuse_flag": true,
  "fraud_type": "UPI_phishing"
}
```

Field requirements:
- `case_id` — string, unique per complaint. Generate this yourself (e.g., `C` + incrementing number or UUID) when a complaint enters your pipeline.
- `predicted_location` — object with `name`, `lat`, `lng`. Even if your model only predicts a cluster/zone, resolve it to a representative lat/lng for the map.
- `time_left_minutes` — integer, from your Golden Hour regression model. Use 0 if the window is estimated to have already passed.
- `confidence_score` — float, 0.0–1.0, from your classification model's probability output.
- `mule_reuse_flag` — boolean, from your network-lookup check.
- `amount`, `fraud_type` — pass through directly from the input complaint.

**Do not rename these fields or change nesting.** If you need to add extra fields (e.g., SHAP explanation text), add them as *additional* keys — never remove or rename the ones above, since the friend's schema is already built against this exact shape.

---

## 4. Tech Stack

- **Data/ML:** Python, Pandas, scikit-learn (Random Forest/XGBoost), NetworkX (mule graph), SHAP (explainability)
- **API:** FastAPI — wraps your trained model so it's callable, not just a notebook script
- **Storage:** SQLite or PostgreSQL for storing complaints + predictions (can start with SQLite for MVP simplicity)
- **Model persistence:** joblib/pickle for saving trained models

---

## 5. API Endpoints You Should Expose

| Endpoint | Method | Purpose |
|---|---|---|
| `/predict` | POST | Accepts a raw complaint object (see Section 5.1), runs the full pipeline, returns the Section 3 shape |
| `/predict/batch` | POST | Accepts a list of complaints, returns a list of predictions — useful for demo/testing with many cases at once |
| `/health` | GET | Simple status check |

### 5.1 Input shape to `/predict` (raw complaint, before your pipeline processes it)

```json
{
  "complaint_id": "raw_1029",
  "timestamp": "2026-08-30T14:22:00Z",
  "fraud_type": "UPI_phishing",
  "amount": 420000,
  "victim_location": "Lucknow",
  "destination_account": "ACC998211",
  "channel": "WhatsApp"
}
```

Your `/predict` endpoint transforms this into the Section 3 output shape.

---

## 6. Integration Plan (Coordinate with Friend)

1. Build and validate your model + `/predict` API entirely against your own synthetic dataset first.
2. Once your API reliably returns the Section 3 shape for test inputs, share the live (or locally-hosted) endpoint URL with your friend.
3. Decide together: does your system **push** predictions to the friend's `/api/cases/ingest` (POST call after each prediction), or does the friend's backend **pull** by calling your `/predict` endpoint? — Recommended for hackathon simplicity: **you push**. After your `/predict` call completes, immediately POST the result to their `/api/cases/ingest`.
4. Run one end-to-end test: feed a raw complaint into your `/predict` → confirm it appears correctly, with correct priority score, on their dashboard.
5. If there's a mismatch, check field names first — almost all integration bugs at this stage are naming/casing mismatches, not logic errors.

---

## 7. Deliverables Checklist

- [ ] Synthetic complaint dataset (2,000+ records) with documented assumptions
- [ ] Feature engineering pipeline
- [ ] Location prediction model (clustering + classifier) trained and evaluated
- [ ] Golden Hour time-prediction (regression) model trained and evaluated
- [ ] Mule reuse detection graph logic (NetworkX)
- [ ] SHAP explainability layer producing human-readable reasoning
- [ ] `/predict` and `/predict/batch` FastAPI endpoints returning the exact Section 3 shape
- [ ] Sample output validated against the shape the friend's dashboard expects
- [ ] Push integration call to friend's `/api/cases/ingest` implemented
- [ ] README documenting how to run your module standalone + sample curl request

---

## 8. What NOT to worry about (Friend's responsibility)

- Priority scoring / ranking logic across multiple cases
- Dashboard UI, map rendering, alerts panel
- Login/admin screens

Your job ends at producing a correct, explainable prediction per complaint in the agreed JSON shape.

---

## 9. Differentiation Reminder (For Your Report/Pitch)

When presenting, emphasize what makes this different from existing approaches (e.g., the 2024 SIH "CrimeTrace-AI" style basic Random Forest projects):

1. **Time-window prediction ("Golden Hour"), not just location** — most existing solutions only predict "where," not "how long until it's too late."
2. **Explainability (SHAP)** — every prediction comes with a reason, not a black-box output.
3. **Mule network reuse detection** — links current case to prior fraud patterns via graph analysis, not isolated case-by-case prediction.
4. **Priority Engine on top (friend's module)** — turns a prediction tool into an operational triage system for police with limited manpower.
