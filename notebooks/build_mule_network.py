"""
Mule Network Detection — SIH26184 (v2 — bipartite design)

v1 approach (linking accounts that shared a hotspot within a time window)
collapsed into one giant connected component — because the small pool of
reused mule accounts naturally "bridges" otherwise unrelated clusters
across the whole country. That's a known artifact (giant-component
percolation), not a useful "ring" signal for a demo.

v2 uses a cleaner, more defensible bipartite graph:
    Account nodes  <-->  Hotspot nodes
    (edge = "this account was used to cash out at this hotspot")

From this we directly read two honest, explainable signals per account:
  - prior_case_count      : how many total complaints reused this account
  - distinct_hotspots_used: how many DIFFERENT locations this account
                             operated across (a local one-off mule stays
                             at 1 location; a coordinated syndicate account
                             shows up across multiple cities)

Both feed into a network_risk_score (0-100) — this is what ultimately
produces the `mule_reuse_flag` sent to the friend's Priority Engine.
"""

import pandas as pd
import numpy as np
import networkx as nx
import joblib
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

df = pd.read_csv(
    BASE_DIR / "data" / "synthetic_complaints.csv",
    parse_dates=["complaint_timestamp"],
).sort_values("complaint_timestamp").reset_index(drop=True)

# ---------------------------------------------------------------------------
# 1. Build bipartite graph: account nodes <-> hotspot nodes
# ---------------------------------------------------------------------------
B = nx.Graph()

accounts = df["destination_account"].unique()
hotspots = df["withdrawal_hotspot_name"].unique()

B.add_nodes_from(accounts, bipartite="account")
B.add_nodes_from(hotspots, bipartite="hotspot")

for _, row in df.iterrows():
    B.add_edge(row["destination_account"], row["withdrawal_hotspot_name"])

print(f"Bipartite graph built: {len(accounts)} accounts, {len(hotspots)} hotspots, "
      f"{B.number_of_edges()} account-hotspot edges")

# ---------------------------------------------------------------------------
# 2. Per-account signals read directly off the graph
# ---------------------------------------------------------------------------
case_counts = df["destination_account"].value_counts().to_dict()

def distinct_hotspots_for(account):
    # neighbors of an account node in the bipartite graph = hotspots it used
    return B.degree[account]

# ---------------------------------------------------------------------------
# 3. Network risk score (0-100)
#    - reuse component: more prior cases -> higher risk (caps at 50 pts)
#    - spread component: more distinct hotspots -> higher risk (caps at 50)
#      (a mule tied to ONE location is lower-priority than one that moves
#       across multiple cities, which signals a bigger coordinated operation)
# ---------------------------------------------------------------------------
def compute_network_risk(account_id):
    prior_cases = case_counts.get(account_id, 0)
    spread = distinct_hotspots_for(account_id) if account_id in B else 1

    is_known = prior_cases > 1
    reuse_component = min(50, (prior_cases - 1) * 10)
    spread_component = min(50, (spread - 1) * 15)

    score = max(0, reuse_component + spread_component)
    return {
        "account_id": account_id,
        "is_known_mule": bool(is_known),
        "prior_case_count": int(prior_cases),
        "distinct_hotspots_used": int(spread),
        "network_risk_score": round(score, 1),
    }

all_scores = pd.DataFrame([compute_network_risk(acc) for acc in accounts])

# ---------------------------------------------------------------------------
# 4. Demo: top 5 highest-risk accounts
# ---------------------------------------------------------------------------
top5 = all_scores.sort_values("network_risk_score", ascending=False).head(5)
print("\nTop 5 highest-risk accounts:")
print(top5.to_string(index=False))

print("\nDistribution of distinct_hotspots_used (spread signal):")
print(all_scores["distinct_hotspots_used"].value_counts().sort_index())

# ---------------------------------------------------------------------------
# 5. Save graph + lookup table for reuse in the API
# ---------------------------------------------------------------------------
joblib.dump({
    "graph": B,
    "case_counts": case_counts,
    "risk_table": all_scores.set_index("account_id").to_dict(orient="index"),
}, BASE_DIR / "models" / "mule_network.joblib")
print("\nSaved -> models/mule_network.joblib")

# ---------------------------------------------------------------------------
# 6. Sanity check against ground-truth mule labels from generation
# ---------------------------------------------------------------------------
gt_mule_accounts = set(df[df["is_mule_account_ground_truth"]]["destination_account"].unique())
detected_as_known = set(all_scores[all_scores["is_known_mule"]]["account_id"])

overlap = len(gt_mule_accounts & detected_as_known)
false_positives = len(detected_as_known - gt_mule_accounts)
print(f"\nGround-truth mule accounts: {len(gt_mule_accounts)}")
print(f"Detected as 'known mule' (reused 2+ times): {len(detected_as_known)}")
print(f"Correctly caught: {overlap} ({overlap/len(gt_mule_accounts)*100:.1f}% of true mules)")
print(f"False positives (unique accounts that coincidentally repeated): {false_positives}")
