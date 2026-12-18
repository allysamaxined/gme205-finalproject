import json
import pandas as pd
from pathlib import Path

from src.spatial import (
    CurbRampObservation,
    PedestrianCrossing,
    RoadSegment,
    SidewalkObservation,
)

from src.rules import (
    SidewalkAvailabilityRule,
    SurfaceConditionRule,
    SidewalkObstructionRule,
    CrossingMarkingRule,
    RampObservationRule
)

# A. Read the route segments
DATA_PATH = Path(__file__).resolve().parent / "data" / "route_segments.geojson"

with DATA_PATH.open(encoding="utf-8-sig") as file:
    route_data = json.load(file)

# B. Create one RoadSegment object per GeoJSON feature
segments = []

for feature in route_data["features"]:
    properties = feature["properties"]

    segment = RoadSegment(
        properties["segment_id"],
        properties["route_id"],
        properties["segment_order"],
        properties["road_name"],
        properties["length_m"],
        feature["geometry"],
    )
    segments.append(segment)

# C. Inspect the objects in route order
segments.sort(key=lambda segment: (segment.route_id, segment.segment_order))

print("RoadSegment objects:", len(segments))
for segment in segments:
    print(f"{segment.segment_id} | {segment.road_name} | {segment.length_m:.2f} m")

# D. Create one SidewalkObservation object per CSV row
sidewalk_path = DATA_PATH.with_name("sidewalk_observations.csv")
sidewalk_rows = pd.read_csv(
    sidewalk_path, encoding="utf-8-sig", keep_default_na=False
)

observations = []
for _, row in sidewalk_rows.iterrows():
    observation = SidewalkObservation(
        row["segment_id"],
        row["side"],
        row["sidewalk_status"],
        row["surface_condition"],
        row["obstruction_type"],
    )
    observations.append(observation)

print("\nSidewalk observation objects:", len(observations))

# E. Create one PedestrianCrossing object per CSV row
crossing_path = DATA_PATH.with_name("pedestrian_crossings.csv")
crossing_rows = pd.read_csv(
    crossing_path, encoding="utf-8-sig", keep_default_na=False
)

crossings = []
for _, row in crossing_rows.iterrows():
    crossing = PedestrianCrossing(
        row["crossing_id"],
        row["segment_id"],
        row["marking_visibility"],
        row["latitude"],
        row["longitude"],
    )
    crossings.append(crossing)

print("\nPedestrian crossing objects:", len(crossings))

# F. Create one CurbRampObservation object per CSV row
ramp_path = DATA_PATH.with_name("curb_ramps.csv")
ramp_rows = pd.read_csv(
    ramp_path, encoding="utf-8-sig", keep_default_na=False
)

ramp_observations = []
for _, row in ramp_rows.iterrows():
    observation = CurbRampObservation(
        row["ramp_id"],
        row["crossing_id"],
        row["approach"],
        row["ramp_status"],
    )
    ramp_observations.append(observation)

print("\nCurb-ramp observation objects:", len(ramp_observations))

# G. Assess sidewalk coverage for each segment side
rule = SidewalkAvailabilityRule()

print("\nSidewalk coverage scores:")
for observation in observations:
    score = rule.evaluate(observation)
    result = "Unknown" if score is None else score
    print(f"{observation.segment_id} | {observation.side} | {result}")

# H. Test the surface-condition rule on A01 and A02
surface_rule = SurfaceConditionRule()

print("\nSurface-condition scores:")
for observation in observations:
    if observation.segment_id in ("A01", "A02"):
        score = surface_rule.evaluate(observation)
        result = "Unknown" if score is None else score
        print(f"{observation.segment_id} | {observation.side} | {result}")

# I. Test the obstruction rule on A01
obstruction_rule = SidewalkObstructionRule()

print("\nA01 obstruction scores:")
for observation in observations:
    if observation.segment_id == "A01":
        score = obstruction_rule.evaluate(observation)
        result = "Unknown" if score is None else score
        print(observation.side, result)

# J. Test the crossing-marking rule
crossing_rule = CrossingMarkingRule()

print("\nCrossing-marking scores:")
for crossing in crossings:
    if crossing.crossing_id in ("PC01", "PC03", "PC07"):
        score = crossing_rule.evaluate(crossing)
        result = "Unknown" if score is None else score
        print(f"{crossing.crossing_id} | {crossing.marking_visibility} | {result}")

# K. Test the curb-ramp rule on PC01
ramp_rule = RampObservationRule()

print("\nPC01 curb-ramp results:")
for crossing in crossings:
    if crossing.crossing_id == "PC01":
        results = ramp_rule.evaluate(crossing, ramp_observations)
        for approach, result in results.items():
            print(approach, result)

# L. Calculate average sidewalk coverage by route and side
route_for_segment = {
    segment.segment_id: segment.route_id for segment in segments
}

sidewalk_results = []
for observation in observations:
    sidewalk_results.append({
        "route": route_for_segment[observation.segment_id],
        "side": observation.side,
        "coverage_score": rule.evaluate(observation),
        "segment_id": observation.segment_id,
    })

sidewalk_table = pd.DataFrame(sidewalk_results)

print("\nAverage sidewalk coverage by route and side")
for (route, side), rows in sidewalk_table.groupby(["route", "side"]):
    # Exclude unknown scores
    scores = rows["coverage_score"].dropna()
    scored_segments = len(scores)

    if scored_segments == 0:
        print(f"Route {route}, {side}: no numeric scores")
        continue

    total_score = scores.sum()
    average_coverage = total_score / scored_segments

    score_terms = " + ".join(f"{score:g}" for score in scores)
    print(
        f"Route {route}, {side}: "
        f"({score_terms}) / {scored_segments} "
        f"= {total_score:g} / {scored_segments} "
        f"(rounded average: {average_coverage:.2f})"
    )

# M. Summarize crossing markings and show ramp results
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

print("\nCrossing findings")
print(crossing_table.to_string(index=False))

# Compare crossing markings and ramp records by route
crossing_routes = crossing_table["segment_ids"].map(route_for_segment)

print("\nCrossing and ramp comparison by route")
for route, rows in crossing_table.groupby(crossing_routes):
    total_crossings = len(rows)

    # Share without markings = crossings scored 0 / inventoried crossings
    unmarked_crossings = (rows["marking_score"] == 0).sum()
    share_without_markings = unmarked_crossings / total_crossings

    # Ramp observation coverage = recorded approaches / possible approaches
    # A recorded Unknown counts. Unobserved means no record exists.
    approaches = rows[["approach_A", "approach_B"]]
    recorded_approaches = (approaches != "Unobserved").sum().sum()
    total_approaches = 2 * total_crossings
    ramp_observation_coverage = recorded_approaches / total_approaches

    print(f"Route {route}, without markings: "
          f"{unmarked_crossings}/{total_crossings} = {share_without_markings:.1%}")
    print(f"Route {route}, ramp observation coverage: "
          f"{recorded_approaches}/{total_approaches} = {ramp_observation_coverage:.1%}")

# N. Export the assessment tables
OUTPUT_DIR = Path(__file__).resolve().parent / "output"
sidewalk_table.to_csv(OUTPUT_DIR / "sidewalk_coverage_results.csv", index=False)
crossing_table.to_csv(OUTPUT_DIR / "crossing_assessment_results.csv", index=False)

# O. Export the inspection list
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

inspection_table = pd.DataFrame(inspection_rows)
inspection_table = inspection_table.sort_values(
    ["group", "location_id", "side_or_approach"],
    ascending=[False, True, True],
)
inspection_table.to_csv(OUTPUT_DIR / "inspection_priorities.csv", index=False)