from pathlib import Path

import pandas as pd

# A. Read the crossing records
DATA_PATH = (
    Path(__file__).resolve().parent.parent
    / "data"
    / "pedestrian_crossings.csv"
)
crossings = pd.read_csv(DATA_PATH, encoding="utf-8-sig")

# B. Inspect the records
print("Number of crossings:", len(crossings))
print(crossings[["crossing_id", "segment_id", "marking_visibility"]].head())

# C. Check crossing IDs and segment links
print("\nMissing crossing IDs:", crossings["crossing_id"].isna().sum())
print("Duplicate crossing IDs:", crossings["crossing_id"].duplicated().sum())
print("Missing segment links:", crossings["segment_id"].isna().sum())
print("Segment links:", ", ".join(sorted(crossings["segment_id"].dropna().unique())))