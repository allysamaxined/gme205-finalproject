class SidewalkAvailabilityRule:
    def evaluate(self, observation):
        scores = {"Present": 2, "Partial": 1, "Absent": 0}
        return scores.get(observation.sidewalk_status)

class SurfaceConditionRule:
    def evaluate(self, observation):
        if observation.sidewalk_status == "Absent":
            return "N/A"

        scores = {"Good": 2, "Fair": 1, "Poor": 0}
        return scores.get(observation.surface_condition)

class SidewalkObstructionRule:
    def evaluate(self, observation):
        if observation.sidewalk_status == "Absent":
            return "N/A"

        obstruction = observation.obstruction_type.strip().lower()
        if obstruction in ("", "unknown", "n/a", "not applicable"):
            return None
        if obstruction == "none":
            return 2
        return 1

class CrossingMarkingRule:
    def evaluate(self, crossing):
        scores = {"Visible": 2, "Partially Visible": 1, "No Markings": 0}
        return scores.get(crossing.marking_visibility)

class RampObservationRule:
    def evaluate(self, crossing, ramp_observations):
        results = {"A": "Unobserved", "B": "Unobserved"}
        scores = {"Present": 2, "Absent": 0, "N/A": "N/A"}

        for observation in ramp_observations:
            if observation.crossing_id == crossing.crossing_id:
                results[observation.approach] = scores.get(
                    observation.ramp_status, "Unknown"
                )

        return results