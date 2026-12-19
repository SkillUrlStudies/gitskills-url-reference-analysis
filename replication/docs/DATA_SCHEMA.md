# Data contracts

Paths below are relative to one output directory unless explicitly prefixed. All files are local. JSON and JSONL are UTF-8. JSON object keys representing depths or levels are decimal strings. Counts and coordinates are integers. Percentages outside formatted tables are numbers on a 0–100 scale or null for a zero denominator. SHA-256 values are lowercase hexadecimal strings. Identifiers use exact equality, including case. The pipeline does not rewrite shared data.

## Source snapshot

Place all shards from the same GitSkills release in two directories, either underneath data/ or directly under the supplied dataset root. Additional columns are ignored by normal runs. Every shard is checked before querying. Integer flags accept DuckDB BIGINT, INTEGER, SMALLINT, TINYINT or UBIGINT. Text columns use VARCHAR. Null text and non-qualifying flags fail selection. The portable synthetic fixture uses the same minimal fields in positional order as [demo.py](../gitskills_replication/demo.py).

| Relation and unit | Required fields | Identification and relationships |
|---|---|---|
| artifacts/*.parquet, one candidate main file | repo_full_name, path, file_sha as text. dedup_primary, content_fetched, content_sha_ok as integers. content as text | Group by file_sha for provenance. Retained package key (repo_full_name, path). |
| artifact_siblings/*.parquet, one composition entry | repo_full_name, artifact_path, entry_name, entry_type as text. entry_size, content_fetched as integers. content as text | (repo_full_name, artifact_path) refers to a main row. Add entry_name for the retained file key. A directory is a row, not a file. |
| url_rings.parquet, one team verdict | repo, url as text. level as integer in 0–5, including TINYINT, UTINYINT, SMALLINT, INTEGER or BIGINT | Unique nonempty (repo, url) key. Optional VARCHAR host_class, flag_source and threat_category are projected as null when absent. Missing flag scope can prevent alias recovery. The exact artifact is necessary for the baseline. |

The archive source audit additionally expects filename, composition_truncated and composition_fetched on main rows and entry_sha on siblings. flag_source is a semicolon-delimited list of provider:scope strings. For the historical join, url means the unchanged indexed spelling. Optional label columns beyond the four named analysis fields (level plus three annotations) never enter classification decisions. The complete inspected physical schema and file identity are in labels.json.

## Views and index

* input_artifacts and input_artifact_siblings combine shards by name. raw_artifacts and raw_artifact_siblings apply any repository restriction. valid_artifacts and valid_siblings apply the [method predicates](METHODOLOGY.md). These views live only inside the current DuckDB connection. The old project used persistent views in work.duckdb and paths.py. Here the CLI binds paths on demand.
* chains.parquet contains the full traversed index for the selected repositories. Expose it as all_links and as url_chains with any depth range applied. The original read-only DuckDB table and historical JSONL share the following logical projection. File order is immaterial.
* A file F is (repo, artifact, source_file). A pair P is (F, url). One F may have many P. The same (repo, url) can match many P. A physical file reused by two packages contributes two F. No row is emitted for an unreachable file or a reached file without a URL.

| Index field | Logical type | Meaning |
|---|---|---|
| repo | VARCHAR | Exact repository identifier |
| artifact | VARCHAR | Original path of the main file inside the repository |
| source_file | VARCHAR | Literal SKILL.md for the root or POSIX entry_name relative to that package |
| url | VARCHAR | Indexed URL spelling before contextual alias resolution |
| depth | integer, stored as BIGINT | Shortest local edge distance from the root |
| chain | VARCHAR[] | Root first, source_file last, length depth + 1, no repeated nodes |

An integration adapter can project the six columns in this order by name. The package checks both directions of EXCEPT ALL when the historical table is available. To compare Parquet exports made by different workers, use the logical relation. Partition ordering and byte checksums of the resulting Parquet files may differ.

## Text evidence and compatibility

**contexts.jsonl** stores one object per retained text version with at least one selected match. Files are contiguous in (repo, artifact, source_file) order. Unique key F plus content_sha256. Each object has F strings, file_id (one-based run-local integer), exported_file (nullable path, null in the new pipeline), content_sha256 (UTF-8 text), index_exact (boolean) and occurrences (nonempty array ordered by url_start).

| Occurrence fields | Type | Meaning |
|---|---|---|
| url, domain | string | Cleaned target and hostname |
| indexed_url | optional string | Original alias when different. Use indexed_url if present, otherwise url, to join back to P. |
| url_start, url_end, start, end | integer | Zero-based character offsets, end exclusive, for target and evidence span in the original text |
| line, column | integer | One-based target position |
| category, rule, basis | string | One of 13 roles, rule identifier, and direct, context or unknown |
| surface | string | prose, heading, quote, table, code, data, metadata, comment or fence |
| example, negated, asserted_delegation | boolean | Historical annotations. All values are included in the reported role counts. |
| headings | array of {line: integer, title: string} | Heading stack at the target |
| column_heading | optional {line: integer, text: string, start: integer, end: integer} | Matched Markdown header |
| matched_text | string | Verbatim local evidence from start to end |
| ring, depth | integer | External level and local graph distance |
| host_class, flag_source, threat_category | nullable string | Metadata copied from the label row |

For cross-run matching use F, content_sha256, url_start, url_end and url. Comparing entire rows would conflate changes in ratings or export metadata with changes in location. There is no global file_id across runs.

**unmatched.jsonl** has one record per selected P without a textual match. Fields are F, indexed_url, ring, depth and reason (missing_content or url_not_matched). A missing pair is distinct from a matched occurrence classified UNKNOWN.

**Historical input only.** An archived run directory supplies contexts.jsonl, unmatched.jsonl, summary.json and review.jsonl. The summary identifies method, scope, rings and top_n. Its rankings and the review subset do not generate T5 or T6. The primary export has no ranking limit. The L5-only control additionally has file cards. Their content and local file identifiers are unnecessary for overlap testing. archive_index.json records the read-only database identity. archived_contexts.json maps the four input names to file identities.

## Compact statistical outputs

Each entry is a JSON object unless indicated. A file identity always contains bytes (integer) and sha256 (string).

| File | Granularity and fields |
|---|---|
| inputs.json | dataset string, input_sha256 of sorted JSON shard mapping, matches_snapshot boolean, shards mapping relative paths to identities. Only the two consumed tables enter this digest. |
| dataset.json | Four source relations keyed by view name. Each has rows and repositories. Raw roots add dedup_primary_rows, raw entries add entry_types, retained siblings add distinct_files. |
| graph.json | Counts of packages, root_collisions and pairs before depth filtering. |
| labels.json | source identity, schema, reference_equal, label_rows and label_keys, duplicate_keys, conflicting_keys, invalid_labels, index_repo_urls, unused_label_keys, missing_label_keys, missing_pairs, indexed_pairs, left_join_pairs, multi_level_urls, multi_level_urls_345, duplicate_pairs, invalid_chains, multiple_file_depths and selected_pairs. Optional index_comparison gives archived_only and rebuilt_only row counts. |
| index.json | sources equals dataset.json. scopes array for all, direct and indirect contains rows, file_urls, urls, hosts, files, artifact_urls, artifacts and repositories. overlap partitions the distinct units into direct_only, indirect_only and both. by_depth and depth_totals hold file_urls, urls, files, repositories, respective _pct fields, lN_urls and unclassified_file_urls. Each depth row adds depth and artifact_urls_at_min_depth. depth_denominators stores the four bases. top_hosts ranks by distinct F. |
| selection.json | Full or demo classifier totals before recounting. eligible_files, analyzed_files, versions, partial_versions, indexed_file_urls, missing_file_urls and missing_content_files. |
| context.json | summary with method, scope, rings, file/version and P counts, occurrences, unique_urls, unique_domains, unique_repositories, known_role_occurrences, files_with_known_role, example_occurrences, negated_occurrences, by_surface, by_depth, by_ring, by_category and top_3_domains / top_3_repositories. by_category maps every role to description, occurrences, files and direct (basis). categories_by_ring is a sparse level → role → count map. Missing cells in this sparse map are zero. Other fields are l5_index_url_spellings, l5_script_hosts, unmatched_reasons, aliases_by_ring (occurrences), override_cases (hash, line and rule) and unmatched_only_files. |
| intermediates.json | format integer 1, population and files mapping the inputs, dataset, labels, index and context JSON files to identities. Archive runs also include both evidence identity files. These are sufficient for report mode. The shipped manifest is locked by reference/verified_manifest.json. |
| tables.json, facts.json | T1–T6 arrays of rows of display strings, including headers and totals, and named formatted quantities used by the prose template. raport.md is the readable version. Optional raport.tex and raport.pdf derive from the same rendering. |
| validation.json | status verified or mismatch, comparison historical or internal only, cells_by_table, cells_checked, record_files_checked, issues with field paths and differences, mode and validation timing. Record checks in portable mode compare recorded identities. Raw records are reread only when supplied in the corresponding stage. |
| run.json | stages keyed by stage name. Each receipt records timestamps in UTC, elapsed seconds, mode, population, settings, Python and DuckDB versions, Python source hashes, dependency timestamps, artifact identities, execution status and optional checks or error. Validation is logged separately. Completed means the stage returned, while verified requires a corresponding check. |

## Separate analyses

* extras.json contains by_depth and by_level matrices of occurrences and roles with n and pct, role_reach (urls, files, repositories), repository_concentration and host_concentration (distinct, total, top_shares of k, n and pct), cumulative (depth, new_urls, cumulative_urls and cumulative_pct), linked_only (level, urls, indirect_only_in_group and indirect_only_in_index, null level for the union) and two coverage percentages.
* sample_design.json records seed, cap, roles and strata with role, level, location, population and selected IDs. annotation.jsonl is keyed by sample_id with matched_text, url, line, url_start, url_end, content_sha256 and null annotation and notes. Do not distribute the design to coders. The text may identify the project or disclose secrets even when repository fields are withheld.
* audit.json contains the results of the source queries, root collision comparison, unmatched partition, run overlap, per-file checks and optional JSONL-versus-DuckDB row comparison. The Markdown repeated-label subset overlaps the compound category.
* reference/original_report.md and reference/expected_results.json preserve the submitted Markdown and historical aggregate layout. The latter includes run metadata and a second L5 diagnostic. Use [the map](RESULTS_MAP.md) to relate it to the new outputs. Neither file supplies report numerators.
