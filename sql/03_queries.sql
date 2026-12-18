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
ORDER BY c.crossing_id;

SELECT
    r.route_id,
    s.side,
    COUNT(*) AS segment_sides,
    ROUND(AVG(CASE s.sidewalk_status
        WHEN 'Present' THEN 2
        WHEN 'Partial' THEN 1
        WHEN 'Absent'  THEN 0
    END), 2) AS mean_coverage_score
FROM sidewalk_observations AS s
JOIN road_segments AS r ON r.segment_id = s.segment_id
GROUP BY r.route_id, s.side
ORDER BY r.route_id, s.side;