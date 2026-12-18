import json
from pathlib import Path

import pandas as pd

from spatial import (
    CurbRampObservation,
    PedestrianCrossing,
    RoadSegment,
    SidewalkObservation,
)
from rules import (
    CrossingMarkingRule,
    RampObservationRule,
    SidewalkAvailabilityRule,
    SidewalkObstructionRule,
    SurfaceConditionRule,
)

project_folder = Path(__file__).resolve().parent
data_folder = project_folder / "data"
output_folder = project_folder / "output"

# A. Load route segments
with (data_folder / "route_segments.geojson").open(encoding="utf-8-sig") as file:
    route_data = json.load(file)

segments = []
for feature in route_data["features"]:
    properties = feature["properties"]
    segments.append(RoadSegment(
        properties["segment_id"],
        properties["route_id"],
        properties["segment_order"],
        properties["road_name"],
        properties["length_m"],
        feature["geometry"],
    ))

route_for_segment = {segment.segment_id: segment.route_id for segment in segments}

# B. Load sidewalk, crossing, and ramp observations
sidewalk_rows = pd.read_csv(
    data_folder / "sidewalk_observations.csv",
    encoding="utf-8-sig",
    keep_default_na=False,
)
crossing_rows = pd.read_csv(
    data_folder / "pedestrian_crossings.csv",
    encoding="utf-8-sig",
    keep_default_na=False,
)
ramp_rows = pd.read_csv(
    data_folder / "curb_ramps.csv",
    encoding="utf-8-sig",
    keep_default_na=False,
)

observations = []
for _, row in sidewalk_rows.iterrows():
    observations.append(SidewalkObservation(
        row["segment_id"],
        row["side"],
        row["sidewalk_status"],
        row["surface_condition"],
        row["obstruction_type"],
    ))

crossings = []
for _, row in crossing_rows.iterrows():
    crossings.append(PedestrianCrossing(
        row["crossing_id"],
        row["segment_id"],
        row["marking_visibility"],
        row["latitude"],
        row["longitude"],
    ))

ramp_observations = []
for _, row in ramp_rows.iterrows():
    ramp_observations.append(CurbRampObservation(
        row["ramp_id"],
        row["crossing_id"],
        row["approach"],
        row["ramp_status"],
    ))

# C. Apply the rules and build the result tables
coverage_rule = SidewalkAvailabilityRule()
crossing_rule = CrossingMarkingRule()
ramp_rule = RampObservationRule()

sidewalk_results = []
for observation in observations:
    sidewalk_results.append({
        "route": route_for_segment[observation.segment_id],
        "side": observation.side,
        "coverage_score": coverage_rule.evaluate(observation),
        "segment_id": observation.segment_id,
    })

sidewalk_table = pd.DataFrame(sidewalk_results)

crossing_results = []
for crossing in crossings:
    approaches = ramp_rule.evaluate(crossing, ramp_observations)
    crossing_results.append({
        "crossing_id": crossing.crossing_id,
        "segment_ids": crossing.segment_id,
        "marking_score": crossing_rule.evaluate(crossing),
        "approach_A": approaches["A"],
        "approach_B": approaches["B"],
    })

crossing_table = pd.DataFrame(crossing_results)

# D. Print the route comparison
print("=== ROUTE COMPARISON ===")
print(f"{len(segments)} segments, {len(observations)} sidewalk-side observations, "
      f"{len(crossings)} crossings, {len(ramp_observations)} ramp approach records.")

print("\nSidewalk coverage by route and side")
print("Left and right face from Vista Mall Taguig toward the school.")
print("Present = 2, Partial = 1, Absent = 0. Unknown scores are excluded.")
print("Each scored segment has equal weight.")

for (route, side), rows in sidewalk_table.groupby(["route", "side"]):
    scores = rows["coverage_score"].dropna()
    scored = len(scores)
    present = (scores == 2).sum()
    partial = (scores == 1).sum()
    absent = (scores == 0).sum()

    print(f"Route {route}, {side}: {present} present, {partial} partial, "
          f"{absent} absent, {len(rows) - scored} unknown")

    if scored == 0:
        print("  Mean: no numeric scores")
        continue

    # Formula 1. Sum of numeric scores divided by scored segments
    total_score = scores.sum()
    mean_score = total_score / scored
    print(f"  Mean: {total_score:g}/{scored} = {mean_score:.2f} "
          f"(0–2 scale, {scored}/{len(rows)} segments scored)")

print("\nCrossing markings and curb-ramp records")
print("Ramp record counts include approaches checked but marked Unknown.")

crossing_routes = crossing_table["segment_ids"].map(route_for_segment)
if crossing_routes.isna().any():
    raise ValueError("A crossing has a segment ID that does not match a route.")

for route, rows in crossing_table.groupby(crossing_routes):
    total_crossings = len(rows)

    # Formula 2. Unmarked crossings divided by inventoried crossings
    unmarked = (rows["marking_score"] == 0).sum()
    share_unmarked = unmarked / total_crossings

    # Formula 3. Recorded ramp approaches divided by possible approaches
    approaches = rows[["approach_A", "approach_B"]]
    total_approaches = 2 * total_crossings
    unobserved = (approaches == "Unobserved").sum().sum()
    recorded = total_approaches - unobserved
    ramp_record_share = recorded / total_approaches

    print(f"Route {route}")
    print(f"  No markings observed: {unmarked}/{total_crossings} = {share_unmarked:.1%}")
    print(f"  Ramp approaches with a record: {recorded}/{total_approaches} "
          f"= {ramp_record_share:.1%} ({unobserved} unobserved)")

# E. Build the inspection list
inspection_rows = []

for _, row in sidewalk_table.iterrows():
    if row["coverage_score"] == 0:
        inspection_rows.append({
            "location_id": row["segment_id"],
            "side_or_approach": row["side"],
            "group": "Observed issue",
            "finding": "Sidewalk absent",
        })

for _, row in crossing_table.iterrows():
    for approach in ("A", "B"):
        result = row[f"approach_{approach}"]

        if result == 0:
            group = "Observed issue"
            finding = "Curb ramp absent"
        elif result in ("Unknown", "Unobserved"):
            group = "Needs verification"
            finding = f"Curb ramp {result.lower()}"
        else:
            continue

        inspection_rows.append({
            "location_id": row["crossing_id"],
            "side_or_approach": approach,
            "group": group,
            "finding": finding,
        })

inspection_table = pd.DataFrame(
    inspection_rows,
    columns=["location_id", "side_or_approach", "group", "finding"],
).sort_values(
    ["group", "location_id", "side_or_approach"],
    ascending=[False, True, True],
)

observed_issues = (inspection_table["group"] == "Observed issue").sum()
needs_verification = (inspection_table["group"] == "Needs verification").sum()
print(f"\nInspection list: {observed_issues} observed issues, "
      f"{needs_verification} approaches needing verification.")

# F. Print individual findings and sample rule checks
coverage_labels = {2: "Present (2)", 1: "Partial (1)", 0: "Absent (0)"}
marking_labels = {
    2: "Visible (2)",
    1: "Partially visible (1)",
    0: "No markings observed (0)",
}
ramp_labels = {2: "Present (2)", 0: "Absent (0)"}

print("\nSidewalk findings by segment and side")
for _, row in sidewalk_table.iterrows():
    status = coverage_labels.get(row["coverage_score"], "Unknown")
    print(f'{row["segment_id"]} | {row["side"]} | {status}')

print("\nCrossing findings")
for _, row in crossing_table.iterrows():
    markings = marking_labels.get(row["marking_score"], "Unknown")
    approach_a = ramp_labels.get(row["approach_A"], row["approach_A"])
    approach_b = ramp_labels.get(row["approach_B"], row["approach_B"])
    print(f'{row["crossing_id"]} | {row["segment_ids"]} | {markings}'
          f" | Approach A: {approach_a} | Approach B: {approach_b}")

print("\nSample rule checks for surface condition and obstruction")
surface_rule = SurfaceConditionRule()
obstruction_rule = SidewalkObstructionRule()

for observation in observations:
    if observation.segment_id in ("A01", "A02"):
        score = surface_rule.evaluate(observation)
        result = "Unknown" if score is None else score
        print(f"{observation.segment_id} | {observation.side} | Surface: {result}")

    if observation.segment_id == "A01":
        score = obstruction_rule.evaluate(observation)
        result = "Unknown" if score is None else score
        print(f"{observation.segment_id} | {observation.side} | Obstruction: {result}")

# G. Save the three CSVs
output_folder.mkdir(exist_ok=True)
sidewalk_table.to_csv(output_folder / "sidewalk_coverage_results.csv", index=False)
crossing_table.to_csv(output_folder / "crossing_assessment_results.csv", index=False)
inspection_table.to_csv(output_folder / "inspection_priorities.csv", index=False)

print("\nSaved three CSV files in", output_folder)