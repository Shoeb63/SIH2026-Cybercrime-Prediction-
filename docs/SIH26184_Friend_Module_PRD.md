# PRD — Cybercrime Withdrawal Intelligence Platform
## Module: Priority Engine + Web Dashboard
### For PS: SIH26184 (Ministry of Home Affairs — Predictive Analytics Framework for Cybercrime Cash Withdrawal Locations)

---

## 1. Project Context (Read First)

This is a two-person SIH project split into two independent modules that get integrated at the end.

- **Person A (Shoeb)** is building the **ML Prediction Engine** — takes a cybercrime complaint and predicts *where* and *when* (time window) the fraud money is likely to be withdrawn.
- **Person B (you)** is building the **Priority Engine + Web Dashboard** — this document.

Your module does **not** need to know how the prediction model works internally. You only need to consume its output in the exact JSON shape defined in Section 4. Build and test everything against mock/sample data first — real integration with Person A's model happens only at the very end, by swapping a mock API call for a real one.

---

## 2. What You Are Building

Two things:

### 2.1 Priority Scoring Engine
When multiple fraud cases are active at the same time (realistic scenario: a city can have 20–30 open cases simultaneously), police have limited manpower and cannot act on all cases at once. Your engine ranks all active cases by urgency, so police know which case to act on first — like a hospital emergency-room triage system.

**Scoring factors (combine into one 0–100 priority score):**

| Factor | Description | Suggested Weight |
|---|---|---|
| Time Urgency | Less time left before predicted withdrawal = higher priority | 40% |
| Amount Impact | Higher fraud amount = higher priority | 20% |
| Prediction Confidence | Higher model confidence = more actionable, higher priority | 20% |
| Mule Network Reuse | If the same account/network was flagged in a past case = higher priority | 20% |

Start with a simple weighted-sum formula (no ML needed). This can be upgraded later — it does not need to be a trained model for the MVP.

```
priority_score = (0.40 * time_urgency_score)
               + (0.20 * amount_score)
               + (0.20 * confidence_score)
               + (0.20 * mule_reuse_score)
```

Normalize each sub-score to 0–100 before combining. Document your normalization logic clearly (e.g., time_urgency_score = 100 when time_left ≤ 5 min, scaling down to 0 at time_left ≥ 120 min).

### 2.2 Web Dashboard (React/Next.js)

**Screens needed:**

1. **Case List / Priority Queue** — table or card view of all active cases, sorted by priority_score descending. Color-coded: Red (≥80), Orange (50–79), Yellow (<50).
2. **Case Detail View** — click a case → see full details: predicted location, time window, amount, confidence, priority reasoning ("why this score").
3. **Map View** — plot predicted withdrawal locations on a map (Leaflet/Mapbox/Google Maps — your choice).
4. **Live Alerts Panel** — banner/toast when a new high-priority case (≥80) comes in.
5. **Admin/Login** — simple auth (can be basic for MVP, doesn't need to be production-grade for SIH demo).

---

## 3. Tech Stack (Recommended — flexible on specifics, NOT on the API contract)

- **Frontend:** React or Next.js, Tailwind CSS
- **Backend/API (yours):** FastAPI or Node.js/Express — your choice, whichever you're faster in
- **Database:** PostgreSQL or MongoDB — to store case history + priority scores
- **Map library:** Leaflet (free, no API key needed) or Mapbox

You own your own backend for the priority engine and dashboard. It is separate from Person A's ML model backend. They get connected at integration time (Section 6).

---

## 4. THE INTEGRATION CONTRACT (Most Important Section — Do Not Change Without Discussing)

This is the exact data shape that connects both modules. Build your entire module — mock data, database schema, UI components — around this shape from day one. If both sides honor this contract, integration at the end should take under an hour.

### 4.1 Input you will receive (from Person A's ML model)

Person A's API will expose an endpoint that returns this shape per case:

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

Field notes:
- `case_id` — string, unique identifier. **Use this exact field name** in your database as the foreign key/join key.
- `time_left_minutes` — integer, minutes remaining in the predicted "Golden Hour" withdrawal window. Can be 0 if already past.
- `confidence_score` — float, 0.0 to 1.0.
- `mule_reuse_flag` — boolean.
- `amount` — integer, in rupees.

### 4.2 Output you produce (Priority Engine result)

Your engine takes a list of the above objects and returns:

```json
{
  "case_id": "C4521",
  "priority_score": 94,
  "priority_tier": "critical",
  "priority_reason": "Low time-left (40 min) and known mule network reuse"
}
```

- `priority_tier` — one of: `"critical"` (≥80), `"high"` (50–79), `"medium"` (25–49), `"low"` (<25)
- `priority_reason` — short human-readable string, auto-generated from whichever factor(s) contributed most to the score

### 4.3 Build a mock data generator now

Do not wait for Person A's real model. Create a small script/JSON file with 15–20 fake cases matching the Section 4.1 shape exactly, with varied values (some urgent, some not, some high-confidence, some low). Build and test your entire dashboard + priority engine against this mock file. This is the single most important thing for smooth integration — **agree on this exact schema before writing any code.**

---

## 5. API Endpoints You Should Expose

| Endpoint | Method | Purpose |
|---|---|---|
| `/api/cases` | GET | Returns all cases with priority scores attached, sorted by score |
| `/api/cases/{case_id}` | GET | Returns full detail for one case |
| `/api/cases/ingest` | POST | Accepts a new case object (Section 4.1 shape) from Person A's model, computes priority, stores it |

`/api/cases/ingest` is the actual integration point — Person A's system will call this endpoint (or you'll call Person A's `/predict` endpoint and pull from it — decide this together in Section 6).

---

## 6. Integration Plan (Do This Last, Together)

1. Both modules are fully built and tested independently against mock data.
2. Agree on integration direction: does Person A's model **push** new cases to your `/api/cases/ingest`, or does your backend **pull** from Person A's `/predict` endpoint on a schedule/webhook? (Recommended: Person A's model pushes via a simple POST call — simplest for a hackathon demo.)
3. Swap your mock data source for a live call to Person A's real endpoint.
4. Run one full end-to-end test: inject a test complaint → confirm it flows through prediction → priority scoring → appears correctly on the dashboard.
5. Fix field-name mismatches only — if the contract in Section 4 was followed exactly, this step should be quick.

---

## 7. Deliverables Checklist

- [ ] Mock case dataset (15–20 sample cases, matching Section 4.1 schema)
- [ ] Priority scoring logic (weighted formula, Section 2.1) implemented and unit-tested on mock data
- [ ] `/api/cases`, `/api/cases/{case_id}`, `/api/cases/ingest` endpoints working against mock data
- [ ] Dashboard: Case List / Priority Queue view
- [ ] Dashboard: Case Detail view
- [ ] Dashboard: Map view with plotted locations
- [ ] Dashboard: Live Alerts panel for critical-tier cases
- [ ] Basic login/admin screen
- [ ] README documenting how to run your module standalone (with mock data)

---

## 8. What NOT to worry about (Person A's responsibility)

- Training the ML model
- Feature engineering on complaint data
- Golden Hour time-window prediction logic
- Model explainability (SHAP etc.)

You only consume the model's output in the JSON shape above — you never need to touch or understand the model itself.
