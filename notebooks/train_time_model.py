"""
Golden Hour Time Prediction Model — SIH26184

Regression model that predicts `time_gap_minutes` — how many minutes are
likely to pass between a complaint being filed and the fraud money actually
being withdrawn. This powers the "Golden Hour countdown" shown on the
dashboard, which is the core differentiator vs. plain location-only
prediction tools.
"""

import pandas as pd
import numpy as np
import joblib
from pathlib import Path
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, r2_score

BASE_DIR = Path(__file__).resolve().parent.parent

df = pd.read_csv(BASE_DIR / "data" / "processed_features.csv")
bundle = joblib.load(BASE_DIR / "models" / "label_encoders.joblib")
FEATURE_COLUMNS = bundle["feature_columns"]

X = df[FEATURE_COLUMNS]
y = df["time_gap_minutes"]

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

reg = RandomForestRegressor(
    n_estimators=300,
    max_depth=8,
    min_samples_leaf=5,
    random_state=42,
)
reg.fit(X_train, y_train)

y_pred = reg.predict(X_test)

mae = mean_absolute_error(y_test, y_pred)
r2 = r2_score(y_test, y_pred)
baseline_mae = mean_absolute_error(y_test, [y_train.mean()] * len(y_test))

print("=== Random Forest — Golden Hour Time Regressor ===")
print(f"Mean Absolute Error: {mae:.2f} minutes")
print(f"Baseline MAE (always predicting mean): {baseline_mae:.2f} minutes")
print(f"R² score: {r2:.3f}")

print("\nFeature importances:")
importances = pd.Series(reg.feature_importances_, index=FEATURE_COLUMNS).sort_values(ascending=False)
print(importances.to_string())

print("\nSample predictions vs actual (first 10 test rows):")
comparison = pd.DataFrame({
    "actual_minutes": y_test.values[:10],
    "predicted_minutes": np.round(y_pred[:10], 1),
})
print(comparison.to_string())

joblib.dump(reg, BASE_DIR / "models" / "time_regressor.joblib")
print("\nModel saved -> models/time_regressor.joblib")
