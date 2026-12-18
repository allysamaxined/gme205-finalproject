import json
from pathlib import Path

# A. Read the GeoJSON file
DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "route_segments.geojson"

with DATA_PATH.open(encoding="utf-8-sig") as file:
    route_data = json.load(file)

# B. Collect the segment IDs
segment_ids = []
for feature in route_data["features"]:
    segment_ids.append(feature["properties"]["segment_id"])

# C. Check the expected segment IDs
expected_ids = [
    "A01", "A02", "A03", "A04", "A05", "A06", "A07",
    "B01", "B02", "B03", "B04", "B05", "B06",
]

print("Feature count:", len(segment_ids))
print("Segment IDs:", ", ".join(sorted(segment_ids)))
print("All 13 IDs appear exactly once:", sorted(segment_ids) == expected_ids)