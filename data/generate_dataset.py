"""
Synthetic Cybercrime Complaint Dataset Generator — SIH26184

Generates realistic fake NCRP-style complaint records with a "ground truth"
withdrawal location + time-gap, used later to train the prediction models.

Since real NCRP complaint-to-withdrawal data is confidential and not publicly
available, this script builds a plausible synthetic dataset based on publicly
known patterns:
  - Common fraud types reported on NCRP (UPI phishing, loan app fraud,
    investment scams, KYC/OTP fraud, job fraud, sextortion)
  - Realistic amount ranges per fraud type
  - A pool of "hotspot" withdrawal zones across a few Indian cities
  - A pool of "mule accounts" — some reused across multiple cases (this
    reuse signal feeds the mule-network detection module later)
"""

import numpy as np
import pandas as pd
from faker import Faker
import random
import uuid
from pathlib import Path
from datetime import datetime, timedelta

# Project root = one level up from this script (data/generate_dataset.py -> sih26184/)
BASE_DIR = Path(__file__).resolve().parent.parent

fake = Faker("en_IN")
random.seed(42)
np.random.seed(42)

N_RECORDS = 4000

# ---------------------------------------------------------------------------
# 1. Fraud type catalogue — (name, min_amount, max_amount, typical_channel)
# ---------------------------------------------------------------------------
FRAUD_TYPES = [
    ("UPI_phishing",        500,    150000, "WhatsApp"),
    ("loan_app_fraud",      2000,   80000,  "SMS"),
    ("investment_scam",     10000,  2000000,"WhatsApp"),
    ("KYC_OTP_fraud",       1000,   300000, "Call"),
    ("job_fraud",           5000,   100000, "Email"),
    ("sextortion",          5000,   500000, "WhatsApp"),
    ("fake_ecommerce",      500,    50000,  "Fake_website"),
    ("SIM_swap_fraud",      10000,  800000, "Call"),
]

CHANNELS = ["WhatsApp", "Call", "SMS", "Email", "Fake_website"]

# ---------------------------------------------------------------------------
# 2. Withdrawal hotspot zones — realistic clusters across a few cities
#    (lat/lng approximate real areas; used so predictions can be plotted)
# ---------------------------------------------------------------------------
HOTSPOTS = [
    ("ATM_Sector62_Noida",        28.6273, 77.3733, "Delhi-NCR"),
    ("ATM_Karol_Bagh_Delhi",      28.6519, 77.1909, "Delhi-NCR"),
    ("ATM_Dwarka_Delhi",          28.5921, 77.0460, "Delhi-NCR"),
    ("Branch_Andheri_Mumbai",     19.1197, 72.8468, "Mumbai"),
    ("ATM_Dadar_Mumbai",          19.0178, 72.8478, "Mumbai"),
    ("ATM_Koramangala_Blr",       12.9352, 77.6245, "Bengaluru"),
    ("Branch_Whitefield_Blr",     12.9698, 77.7500, "Bengaluru"),
    ("ATM_Hazratganj_Lucknow",    26.8544, 80.9462, "Lucknow"),
    ("ATM_Gomti_Nagar_Lucknow",   26.8467, 81.0072, "Lucknow"),
    ("ATM_Raebareli_Town",        26.2309, 81.2334, "Raebareli"),
    ("Branch_Salt_Lake_Kolkata",  22.5820, 88.4177, "Kolkata"),
    ("ATM_Anna_Nagar_Chennai",    13.0850, 80.2101, "Chennai"),
    ("ATM_Banjara_Hills_Hyd",     17.4126, 78.4482, "Hyderabad"),
    ("ATM_Vaishali_Ghaziabad",    28.6469, 77.3381, "Delhi-NCR"),
    ("Branch_Indiranagar_Blr",    12.9719, 77.6412, "Bengaluru"),
]

# Which hotspot REGION each victim city typically feeds into. Modeled on a
# realistic assumption: cash-out mules mostly operate in the same metro
# region as the victim, or a well-known "corridor" region for that fraud
# ring, rather than a purely random national location.
VICTIM_CITY_TO_REGION = {
    "Lucknow":    "Lucknow",
    "Raebareli":  "Raebareli",
    "Kanpur":     "Lucknow",
    "Delhi":      "Delhi-NCR",
    "Noida":      "Delhi-NCR",
    "Ghaziabad":  "Delhi-NCR",
    "Mumbai":     "Mumbai",
    "Bengaluru":  "Bengaluru",
    "Kolkata":    "Kolkata",
    "Chennai":    "Chennai",
    "Hyderabad":  "Hyderabad",
}

REGION_TO_HOTSPOTS = {}
for h in HOTSPOTS:
    REGION_TO_HOTSPOTS.setdefault(h[3], []).append(h)

# ---------------------------------------------------------------------------
# 3. Mule account pool — some accounts get reused across multiple complaints
#    (~18% of accounts are "repeat offenders" used in 2-5 cases)
# ---------------------------------------------------------------------------
N_UNIQUE_ACCOUNTS = N_RECORDS * 15  # large pool so accidental collisions are rare
N_MULE_ACCOUNTS = 120  # smaller pool, reused often

unique_accounts = [f"ACC{100000 + i}" for i in range(N_UNIQUE_ACCOUNTS)]
mule_accounts = [f"ACC{900000 + i}" for i in range(N_MULE_ACCOUNTS)]


def pick_destination_account():
    """~20% chance the destination account is a known mule (reused) account."""
    if random.random() < 0.20:
        return random.choice(mule_accounts), True
    return random.choice(unique_accounts), False


def pick_hotspot_for_victim(victim_city, fraud_type):
    """
    Realistic assumption: withdrawal usually happens in the same regional
    corridor as the victim (75% of the time), with fraud type adding a
    metro-skew for high-value scams. 25% of the time it's a random/other
    region (mules operating cross-state), which keeps the task non-trivial
    rather than deterministic.
    """
    home_region = VICTIM_CITY_TO_REGION.get(victim_city, "Delhi-NCR")

    if random.random() < 0.75:
        candidates = REGION_TO_HOTSPOTS[home_region]
    else:
        candidates = HOTSPOTS

    if fraud_type in ("investment_scam", "SIM_swap_fraud") and random.random() < 0.5:
        metro_hotspots = [h for h in HOTSPOTS if h[3] in ("Delhi-NCR", "Mumbai", "Bengaluru")]
        candidates = metro_hotspots

    return random.choice(candidates)


def sample_time_gap_minutes(amount, fraud_type, hour_of_day):
    """
    Time between complaint filing and actual/likely withdrawal.

    Modeled with multiple realistic drivers so the relationship is
    learnable (not pure noise), while still keeping genuine randomness:
      - Higher amounts get cashed out FASTER (urgency to beat a freeze)
      - Certain fraud types (SIM-swap, KYC/OTP) tend to be executed fast
        since the scammer already has live account access
      - Late-night/very-early-hour complaints see slightly slower
        withdrawal (mules also sleep), a mild but real operational pattern
      - A smaller multiplicative log-normal noise term keeps it realistic
        without drowning out the systematic signal
    """
    base = 55.0  # base minutes before adjustments

    # Amount effect — log scale so it doesn't blow up for huge amounts
    amount_factor = 1.0 - min(0.65, np.log1p(amount) / 22)

    # Fraud-type urgency multiplier
    fast_types = {"SIM_swap_fraud": 0.55, "KYC_OTP_fraud": 0.6, "UPI_phishing": 0.7}
    slow_types = {"job_fraud": 1.3, "investment_scam": 1.15}
    type_factor = fast_types.get(fraud_type, slow_types.get(fraud_type, 1.0))

    # Time-of-day effect — late night/early morning slightly slower
    if hour_of_day >= 23 or hour_of_day <= 4:
        hour_factor = 1.25
    else:
        hour_factor = 1.0

    mean_minutes = base * amount_factor * type_factor * hour_factor
    mean_minutes = max(4, mean_minutes)

    # Multiplicative log-normal noise (keeps signal learnable, adds realism)
    noise = np.random.lognormal(mean=0, sigma=0.35)
    result = mean_minutes * noise

    return max(2, round(result))


records = []
for i in range(N_RECORDS):
    fraud_type, amt_min, amt_max, typical_channel = random.choice(FRAUD_TYPES)
    amount = int(np.random.uniform(amt_min, amt_max))

    channel = typical_channel if random.random() < 0.7 else random.choice(CHANNELS)

    complaint_time = fake.date_time_between(start_date="-9M", end_date="now")

    dest_account, is_mule = pick_destination_account()

    victim_city = random.choice(
        ["Lucknow", "Raebareli", "Delhi", "Noida", "Mumbai", "Bengaluru",
         "Kolkata", "Chennai", "Hyderabad", "Kanpur", "Ghaziabad"]
    )

    hotspot_name, lat, lng, city = pick_hotspot_for_victim(victim_city, fraud_type)

    # add small geo noise so points aren't stacked exactly on the hotspot
    lat_noisy = round(lat + np.random.normal(0, 0.008), 6)
    lng_noisy = round(lng + np.random.normal(0, 0.008), 6)

    time_gap = sample_time_gap_minutes(amount, fraud_type, complaint_time.hour)
    withdrawal_time = complaint_time + timedelta(minutes=int(time_gap))

    records.append({
        "complaint_id": f"C{10000 + i}",
        "complaint_timestamp": complaint_time.isoformat(),
        "fraud_type": fraud_type,
        "amount": amount,
        "channel": channel,
        "victim_city": victim_city,
        "destination_account": dest_account,
        "is_mule_account_ground_truth": is_mule,  # used to validate mule-graph later, not fed directly as a feature
        "withdrawal_hotspot_name": hotspot_name,
        "withdrawal_lat": lat_noisy,
        "withdrawal_lng": lng_noisy,
        "withdrawal_city": city,
        "time_gap_minutes": time_gap,
        "withdrawal_timestamp": withdrawal_time.isoformat(),
    })

df = pd.DataFrame(records)

out_path = BASE_DIR / "data" / "synthetic_complaints.csv"
out_path.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(out_path, index=False)

print(f"Generated {len(df)} records -> {out_path}")
print("\nFraud type distribution:")
print(df["fraud_type"].value_counts())
print("\nAmount stats:")
print(df["amount"].describe())
print("\nTime gap (minutes) stats:")
print(df["time_gap_minutes"].describe())
print("\nMule account reuse rate:", df["is_mule_account_ground_truth"].mean())
print("\nSample rows:")
print(df.head(5).to_string())
