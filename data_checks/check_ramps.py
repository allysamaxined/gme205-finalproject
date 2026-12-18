from pathlib import Path

import pandas as pd

# A. Read the CSV files
DATA_FOLDER = Path(__file__).resolve().parent.parent / "data"
ramps = pd.read_csv(DATA_FOLDER / "curb_ramps.csv", encoding="utf-8-sig")
crossings = pd.read_csv(
    DATA_FOLDER / "pedestrian_crossings.csv", encoding="utf-8-sig"
)

# B. Inspect the ramp approach records
print("Number of approach records:", len(ramps))
print(ramps[["ramp_id", "crossing_id", "approach", "ramp_status"]].head())

# C. Check IDs and count approaches per crossing
print("\nMissing ramp IDs:", ramps["ramp_id"].isna().sum())
print("Duplicate ramp IDs:", ramps["ramp_id"].duplicated().sum())
print("Invalid crossing links:", (~ramps["crossing_id"].isin(crossings["crossing_id"])).sum())
print("Invalid approach labels:", (~ramps["approach"].isin(["A", "B"])).sum())

approach_counts = ramps.groupby(["crossing_id", "approach"]).size().unstack()
print("\nRows per crossing and approach:")
print(approach_counts.reindex(index=crossings["crossing_id"], columns=["A", "B"]))