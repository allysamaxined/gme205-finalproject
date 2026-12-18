from pathlib import Path

import pandas as pd

# A. Read the sidewalk observations
DATA_PATH = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "sidewalk_observations.csv"
)
sidewalks = pd.read_csv(DATA_PATH, encoding="utf-8-sig")

# B. Inspect the records
print("Number of rows:", len(sidewalks))
print("First five observations:")
print(sidewalks[["segment_id", "side", "sidewalk_status"]].head())

# C. Check the segment and side pairs
print("\nRows per segment and side:")
print(sidewalks.groupby(["segment_id", "side"]).size().unstack())