class RoadSegment:
    def __init__(self, segment_id, route_id, segment_order, road_name,
                 length_m, geometry):
        self.segment_id = segment_id
        self.route_id = route_id
        self.segment_order = segment_order
        self.road_name = road_name
        self.length_m = length_m
        self.geometry = geometry

class SidewalkObservation:
    def __init__(self, segment_id, side, sidewalk_status,
                 surface_condition, obstruction_type):
        self.segment_id = segment_id
        self.side = side
        self.sidewalk_status = sidewalk_status
        self.surface_condition = surface_condition
        self.obstruction_type = obstruction_type

class PedestrianCrossing:
    def __init__(self, crossing_id, segment_id, marking_visibility,
                 latitude, longitude):
        self.crossing_id = crossing_id
        self.segment_id = segment_id
        self.marking_visibility = marking_visibility
        self.latitude = latitude
        self.longitude = longitude

class CurbRampObservation:
    def __init__(self, ramp_id, crossing_id, approach, ramp_status):
        self.ramp_id = ramp_id
        self.crossing_id = crossing_id
        self.approach = approach
        self.ramp_status = ramp_status