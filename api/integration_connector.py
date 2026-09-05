"""
Integration Connector — SIH26184

Pushes a completed prediction (output of pipeline.process_complaint) to the
friend's Priority Engine / Dashboard backend, at the `/api/cases/ingest`
endpoint defined in their PRD (Section 5).

This is the ONLY file that needs to change when wiring the two modules
together at the end — everything else (models, pipeline, API) stays as-is.

Usage:
    from integration_connector import push_to_dashboard
    result = process_complaint(raw_complaint)
    push_to_dashboard(result)

Or run standalone against a mock/local friend-backend URL for testing.
"""

import requests

# UPDATE THIS once the friend's backend is deployed/running locally.
# During development, point it at their local server, e.g. http://localhost:3000
FRIEND_DASHBOARD_INGEST_URL = "http://localhost:3000/api/cases/ingest"


def push_to_dashboard(prediction: dict, url: str = FRIEND_DASHBOARD_INGEST_URL, timeout: int = 5) -> dict:
    """
    Sends a completed prediction to the friend's dashboard.
    Returns a status dict — never raises, so a dashboard outage doesn't
    crash the prediction pipeline (log and continue).
    """
    try:
        response = requests.post(url, json=prediction, timeout=timeout)
        response.raise_for_status()
        return {"pushed": True, "status_code": response.status_code}
    except requests.exceptions.RequestException as e:
        return {"pushed": False, "error": str(e)}


if __name__ == "__main__":
    # Quick standalone test — requires the friend's backend to be running
    # locally at FRIEND_DASHBOARD_INGEST_URL. Safe to run even if it's not
    # up yet — it will just report a connection error instead of crashing.
    from pipeline import process_complaint

    sample_complaint = {
        "complaint_id": "raw_push_test",
        "timestamp": "2026-08-30T14:22:00",
        "fraud_type": "UPI_phishing",
        "amount": 250000,
        "victim_location": "Lucknow",
        "destination_account": "ACC900007",
        "channel": "WhatsApp",
    }

    prediction = process_complaint(sample_complaint)
    print("Prediction generated:")
    print(prediction)

    push_result = push_to_dashboard(prediction)
    print("\nPush result:")
    print(push_result)
