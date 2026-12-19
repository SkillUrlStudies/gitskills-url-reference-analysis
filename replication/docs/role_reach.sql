-- Bind the path to the completed L0–L5 run's contexts.jsonl as the only parameter.
-- One row per included occurrence, then one row per repo for the union of both roles.
WITH flattened AS (
    SELECT repo, artifact, source_file, unnest(occurrences) AS hit
    FROM read_json(?, format='newline_delimited', maximum_object_size=100000000,
        columns={repo:'VARCHAR', artifact:'VARCHAR', source_file:'VARCHAR',
                 occurrences:'STRUCT(category VARCHAR,depth INTEGER,ring INTEGER)[]'})
), per_repo AS (
    SELECT repo, count(*) AS hits,
           count(*) FILTER (WHERE hit.depth > 0) AS linked,
           count(*) FILTER (WHERE hit.ring < 3) AS lower_levels,
           count(DISTINCT (artifact, source_file)) AS files,
           count(DISTINCT hit.category) AS roles
    FROM flattened
    WHERE hit.category IN ('FOLLOW_INSTRUCTIONS','AUTHORITY_TRANSFER')
    GROUP BY repo
)
SELECT sum(hits) AS occurrences,
       sum(linked) AS linked_occurrences,
       sum(lower_levels) AS l0_l2_occurrences,
       sum(hits - lower_levels) AS l3_l5_occurrences,
       sum(files) AS files, count(*) AS repositories,
       count(*) FILTER (WHERE roles = 2) AS both_roles,
       count(*) FILTER (WHERE linked = hits) AS linked_only,
       count(*) FILTER (WHERE linked = 0) AS main_only,
       count(*) FILTER (WHERE linked BETWEEN 1 AND hits - 1) AS both_locations,
       count(*) FILTER (WHERE lower_levels = hits) AS l0_l2_only,
       count(*) FILTER (WHERE lower_levels = 0) AS l3_l5_only,
       count(*) FILTER (WHERE lower_levels BETWEEN 1 AND hits - 1) AS both_level_groups
FROM per_repo;
