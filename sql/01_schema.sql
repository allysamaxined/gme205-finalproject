CREATE TABLE road_segments (
    segment_id    text PRIMARY KEY,
    route_id      text NOT NULL,
    segment_order integer NOT NULL,
    road_name     text,
    length_m      double precision NOT NULL,
    geom          geometry(LineString, 4326) NOT NULL
);

CREATE TABLE sidewalk_observations (
    segment_id        text REFERENCES road_segments(segment_id),
    side              text CHECK (side IN ('Left', 'Right')),
    sidewalk_status   text NOT NULL,
    gap_observed      text,
    surface_material  text,
    surface_condition text,
    obstruction_type  text,
    tree_present      text,
    source            text,
    observation_date  date,
    notes             text,
    PRIMARY KEY (segment_id, side)
);

CREATE TABLE pedestrian_crossings (
	crossing_id       text PRIMARY KEY,
	segment_id        text NOT NULL REFERENCES road_segments(segment_id),
	location_description text,
	marking_visibility text NOT NULL,
	latitude          double precision,
	longitude         double precision,
	source            text,
	observation_date  date,
	notes             text
);

CREATE TABLE curb_ramp_observations (
    ramp_id          text PRIMARY KEY,
    crossing_id      text NOT NULL REFERENCES pedestrian_crossings(crossing_id),
    approach         text NOT NULL CHECK (approach IN ('A', 'B')),
    ramp_landmark    text,
    ramp_status      text NOT NULL,
    latitude         double precision,
    longitude        double precision,
    source           text,
    observation_date date,
    notes            text,
    UNIQUE (crossing_id, approach)
);

SELECT COUNT(*) FROM road_segments;

SELECT side, COUNT(*) AS observation_count
FROM sidewalk_observations
GROUP BY side
ORDER BY side;

SELECT COUNT(*) FROM pedestrian_crossings;

SELECT ramp_status, COUNT(*) AS observations
FROM curb_ramp_observations
GROUP BY ramp_status
ORDER BY ramp_status;

SELECT
    c.crossing_id,
    c.segment_id,
    c.marking_visibility,
    COALESCE(a.ramp_status, 'Unobserved') AS approach_a,
    COALESCE(b.ramp_status, 'Unobserved') AS approach_b
FROM pedestrian_crossings AS c
LEFT JOIN curb_ramp_observations AS a
    ON a.crossing_id = c.crossing_id AND a.approach = 'A'
LEFT JOIN curb_ramp_observations AS b
    ON b.crossing_id = c.crossing_id AND b.approach = 'B'
-- WHERE c.crossing_id = 'PC01'
ORDER BY c.crossing_id;
