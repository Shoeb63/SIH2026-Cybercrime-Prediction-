"""
Location Prediction Model — SIH26184

Two parts:
  1. DBSCAN clustering on historical withdrawal lat/lng — demonstrates that
     hotspot zones can be discovered from data (useful for the pitch: "we
     don't hardcode zones, we detect them"), and validates that our synthetic
     hotspots are recoverable as distinct clusters.
  2. Random Forest classifier — given a new complaint's features, predicts
     WHICH hotspot zone the withdrawal is most likely to happen at, with a
     confidence score (max class probability).
"""

import pandas as pd
import numpy as np
import joblib
from pathlib import Path
from sklearn.cluster import DBSCAN
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report, top_k_accuracy_score

BASE_DIR = Path(__file__).resolve().parent.parent

df = pd.read_csv(BASE_DIR / "data" / "processed_features.csv")
bundle = joblib.load(BASE_DIR / "models" / "label_encoders.joblib")
FEATURE_COLUMNS = bundle["feature_columns"]
encoders = bundle["encoders"]

# ---------------------------------------------------------------------------
# PART 1 — DBSCAN clustering on withdrawal coordinates (unsupervised check)
# ---------------------------------------------------------------------------
coords = df[["withdrawal_lat", "withdrawal_lng"]].values
db = DBSCAN(eps=0.03, min_samples=15).fit(coords)
n_clusters = len(set(db.labels_)) - (1 if -1 in db.labels_ else 0)
n_noise = list(db.labels_).count(-1)

print("=== DBSCAN Clustering Validation ===")
print(f"Clusters found: {n_clusters}  (true hotspots used in generation: {df['withdrawal_hotspot_name'].nunique()})")
print(f"Noise points (unclustered): {n_noise} / {len(df)}")

# ---------------------------------------------------------------------------
# PART 2 — Random Forest classifier: predict hotspot from complaint features
# ---------------------------------------------------------------------------
X = df[FEATURE_COLUMNS]
y = df["withdrawal_hotspot_enc"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42, stratify=y
)

clf = RandomForestClassifier(
    n_estimators=300,
    max_depth=10,
    min_samples_leaf=5,
    random_state=42,
    class_weight="balanced",
)
clf.fit(X_train, y_train)

y_pred = clf.predict(X_test)
y_proba = clf.predict_proba(X_test)

acc = accuracy_score(y_test, y_pred)
top3_acc = top_k_accuracy_score(y_test, y_proba, k=3, labels=clf.classes_)

n_classes = df["withdrawal_hotspot_enc"].nunique()
random_baseline = 1 / n_classes

print("\n=== Random Forest — Location Classifier ===")
print(f"Number of hotspot classes: {n_classes}")
print(f"Random baseline accuracy (guessing): {random_baseline:.3f}")
print(f"Top-1 accuracy: {acc:.3f}")
print(f"Top-3 accuracy: {top3_acc:.3f}")

print("\nFeature importances:")
importances = pd.Series(clf.feature_importances_, index=FEATURE_COLUMNS).sort_values(ascending=False)
print(importances.to_string())

# Save the trained model
joblib.dump(clf, BASE_DIR / "models" / "location_classifier.joblib")
print("\nModel saved -> models/location_classifier.joblib")
