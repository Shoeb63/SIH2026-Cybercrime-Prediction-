"""
Feature Engineering — SIH26184

Transforms raw synthetic complaint records into model-ready features for:
  1. Location prediction (classification -> withdrawal_hotspot_name)
  2. Golden Hour time prediction (regression -> time_gap_minutes)
  3. Mule-reuse signal (a *temporal* count of how many times this destination
     account has appeared in PRIOR complaints — computed without leaking
     future information, same way it would work in a real live system)

Output:
  - data/processed_features.csv        (model-ready table)
  - models/label_encoders.joblib       (encoders reused later by the API
                                          so live requests get encoded the
                                          same way as training data)
"""

import pandas as pd
import numpy as np
from sklearn.preprocessing import LabelEncoder
from pathlib import Path
import joblib

# Project root = one level up from this script (notebooks/feature_engineering.py -> sih26184/)
BASE_DIR = Path(__file__).resolve().parent.parent

df = pd.read_csv(BASE_DIR / "data" / "synthetic_complaints.csv",
                  parse_dates=["complaint_timestamp", "withdrawal_timestamp"])

# Sort chronologically — required for the temporal mule-reuse count below
df = df.sort_values("complaint_timestamp").reset_index(drop=True)

# ---------------------------------------------------------------------------
# 1. Time-based features
# ---------------------------------------------------------------------------
df["hour_of_day"] = df["complaint_timestamp"].dt.hour
df["day_of_week"] = df["complaint_timestamp"].dt.dayofweek  # 0=Mon
df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)
df["is_night"] = df["hour_of_day"].apply(lambda h: 1 if (h >= 22 or h <= 5) else 0)

# ---------------------------------------------------------------------------
# 2. Amount features
# ---------------------------------------------------------------------------
def amount_bucket(a):
    if a < 10000:
        return "low"
    elif a < 100000:
        return "medium"
    elif a < 500000:
        return "high"
    else:
        return "very_high"

df["amount_bucket"] = df["amount"].apply(amount_bucket)
df["amount_log"] = np.log1p(df["amount"])

# ---------------------------------------------------------------------------
# 3. Temporal mule-reuse count (NO LEAKAGE — only counts PRIOR occurrences
#    of this destination_account before the current complaint's timestamp)
#    This mirrors exactly what the live API will be able to compute at
#    prediction time: "how many earlier complaints named this account."
# ---------------------------------------------------------------------------
df["prior_account_reuse_count"] = (
    df.groupby("destination_account").cumcount()
)
df["is_known_mule_signal"] = (df["prior_account_reuse_count"] > 0).astype(int)

# ---------------------------------------------------------------------------
# 4. Categorical encoding (label-encode; encoders saved for API reuse)
# ---------------------------------------------------------------------------
categorical_cols = ["fraud_type", "channel", "victim_city", "amount_bucket"]
encoders = {}

for col in categorical_cols:
    le = LabelEncoder()
    df[col + "_enc"] = le.fit_transform(df[col])
    encoders[col] = le

# Target for location classification also needs encoding
target_le = LabelEncoder()
df["withdrawal_hotspot_enc"] = target_le.fit_transform(df["withdrawal_hotspot_name"])
encoders["withdrawal_hotspot_name"] = target_le

# ---------------------------------------------------------------------------
# 5. Final feature set used by the models (documented here so the API's
#    live feature-building code stays in sync with training)
# ---------------------------------------------------------------------------
FEATURE_COLUMNS = [
    "hour_of_day", "day_of_week", "is_weekend", "is_night",
    "amount", "amount_log",
    "fraud_type_enc", "channel_enc", "victim_city_enc", "amount_bucket_enc",
    "prior_account_reuse_count", "is_known_mule_signal",
]

out_path = BASE_DIR / "data" / "processed_features.csv"
df.to_csv(out_path, index=False)

encoders_path = BASE_DIR / "models" / "label_encoders.joblib"
encoders_path.parent.mkdir(parents=True, exist_ok=True)
joblib.dump({"encoders": encoders, "feature_columns": FEATURE_COLUMNS}, encoders_path)

print(f"Processed dataset saved -> {out_path}  ({len(df)} rows)")
print(f"Encoders saved -> {encoders_path}")
print("\nFeature columns used by models:")
for c in FEATURE_COLUMNS:
    print(" -", c)

print("\nSample processed rows:")
print(df[FEATURE_COLUMNS + ["withdrawal_hotspot_name", "time_gap_minutes"]].head(5).to_string())

print("\nMule signal sanity check:")
print("Rows where is_known_mule_signal=1:", df["is_known_mule_signal"].sum())
print("Rows where ground-truth mule=True:", df["is_mule_account_ground_truth"].sum())
