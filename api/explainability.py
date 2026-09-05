"""
SHAP Explainability Layer — SIH26184

This is the core differentiator vs. plain black-box prediction tools.
For every prediction, we don't just output a number — we output WHY,
using SHAP (SHapley Additive exPlanations) to identify which features
pushed the prediction in which direction, then translate that into a
human-readable sentence a police officer (not a data scientist) can read.

This module is imported directly by the FastAPI service later (Step 9),
so the logic here is written as reusable functions, not just a one-off
notebook demo.
"""

import pandas as pd
import numpy as np
import shap
import joblib

# ---------------------------------------------------------------------------
# Friendly names for features — used when building explanation sentences
# ---------------------------------------------------------------------------
FEATURE_LABELS = {
    "hour_of_day": "time of day the complaint was filed",
    "day_of_week": "day of the week",
    "is_weekend": "weekend timing",
    "is_night": "late-night timing",
    "amount": "fraud amount",
    "amount_log": "fraud amount",
    "fraud_type_enc": "fraud type",
    "channel_enc": "communication channel used",
    "victim_city_enc": "victim's location",
    "amount_bucket_enc": "amount category",
    "prior_account_reuse_count": "how often this account was used before",
    "is_known_mule_signal": "known mule account history",
}


def _top_contributing_features(shap_row, feature_names, feature_values, top_n=2):
    """
    Given SHAP values for one prediction, return the top N features that
    pushed the prediction UP (positive contribution), as a list of
    (friendly_label, raw_feature_name, shap_value) tuples.
    De-duplicates by friendly label (e.g. amount/amount_log both map to
    "fraud amount" — only the stronger of the two should be shown).
    """
    pairs = list(zip(feature_names, shap_row, feature_values))
    positive = [p for p in pairs if p[1] > 0]
    positive_sorted = sorted(positive, key=lambda x: abs(x[1]), reverse=True)

    if len(positive_sorted) < top_n:
        all_sorted = sorted(pairs, key=lambda x: abs(x[1]), reverse=True)
    else:
        all_sorted = positive_sorted

    seen_labels = set()
    chosen = []
    for f, val, fval in all_sorted:
        label = FEATURE_LABELS.get(f, f)
        if label in seen_labels:
            continue
        seen_labels.add(label)
        chosen.append((label, f, val))
        if len(chosen) == top_n:
            break

    return chosen


def build_location_explanation(shap_values_for_class, feature_names, feature_row, confidence):
    """Builds a human-readable explanation for a location prediction."""
    top_features = _top_contributing_features(
        shap_values_for_class, feature_names, feature_row.values, top_n=2
    )
    reasons = " and ".join([label for label, _, _ in top_features])
    confidence_word = "High" if confidence >= 0.5 else ("Moderate" if confidence >= 0.25 else "Low")
    return f"{confidence_word} confidence — driven mainly by {reasons}."


def build_time_explanation(shap_values_row, feature_names, feature_row):
    """Builds a human-readable explanation for a Golden Hour time prediction."""
    top_features = _top_contributing_features(
        shap_values_row, feature_names, feature_row.values, top_n=2
    )
    reasons = " and ".join([label for label, _, _ in top_features])
    return f"Time estimate driven mainly by {reasons}."


# ---------------------------------------------------------------------------
# Demo — run explainability on a handful of test complaints
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    from pathlib import Path

    BASE_DIR = Path(__file__).resolve().parent.parent

    df = pd.read_csv(BASE_DIR / "data" / "processed_features.csv")
    bundle = joblib.load(BASE_DIR / "models" / "label_encoders.joblib")
    FEATURE_COLUMNS = bundle["feature_columns"]
    encoders = bundle["encoders"]

    loc_model = joblib.load(BASE_DIR / "models" / "location_classifier.joblib")
    time_model = joblib.load(BASE_DIR / "models" / "time_regressor.joblib")

    sample = df.sample(5, random_state=7)
    X_sample = sample[FEATURE_COLUMNS]

    print("=== Building SHAP explainers (TreeExplainer — fast for Random Forests) ===")
    loc_explainer = shap.TreeExplainer(loc_model)
    time_explainer = shap.TreeExplainer(time_model)

    loc_shap_values = loc_explainer.shap_values(X_sample)
    time_shap_values = time_explainer.shap_values(X_sample)

    print("\n=== Sample Explanations ===\n")
    for i, (idx, row) in enumerate(X_sample.iterrows()):
        pred_class = loc_model.predict(row.to_frame().T)[0]
        pred_proba = loc_model.predict_proba(row.to_frame().T)[0]
        confidence = pred_proba[pred_class]
        pred_hotspot = encoders["withdrawal_hotspot_name"].inverse_transform([pred_class])[0]

        pred_time = time_model.predict(row.to_frame().T)[0]

        # shap_values for multi-class RF: shape (n_samples, n_features, n_classes) in new SHAP versions
        if isinstance(loc_shap_values, list):
            class_shap = loc_shap_values[pred_class][i]
        else:
            class_shap = loc_shap_values[i, :, pred_class]

        loc_explanation = build_location_explanation(
            class_shap, FEATURE_COLUMNS, row, confidence
        )
        time_explanation = build_time_explanation(
            time_shap_values[i], FEATURE_COLUMNS, row
        )

        print(f"Case {i+1}:")
        print(f"  Predicted location : {pred_hotspot}  (confidence: {confidence:.2f})")
        print(f"  -> {loc_explanation}")
        print(f"  Predicted time     : {pred_time:.0f} minutes")
        print(f"  -> {time_explanation}")
        print()
