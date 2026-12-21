# GitSkills replication method

This module measures static reachability and textual cues. The sampling frame is the supplied GitSkills snapshot. It contains neither agent traces nor an observation of which resource was fetched, trusted or executed. External ratings are covariates supplied by the team. No remote URL is resolved or fetched.

The [evidence map](RESULTS_MAP.md) connects these definitions to the original tables. The [data contract](DATA_SCHEMA.md) describes the keys and files. Source fingerprints in [provenance](../reference/provenance.json) identify the original implementation. The packaged classifier follows the original order in passages.py, sources.py, usage.py, pipeline.py and statistics.py. Changes to execution concern input adapters, partitioning, integrity checks, reporting and parallelism. The two index reconstruction decisions below are explicit.

## 1. Sampling frame and file identity

1. Read every Parquet shard in artifacts and artifact_siblings. The default uses all repositories. An optional exact, case-sensitive repository list is applied first. For a sample, rank distinct raw artifact repository names by DuckDB SHA-256 of the UTF-8 string `seed|repo_full_name`, break ties by name and take the requested prefix. Apply the same names to both tables before any content selection. A sampled copy may lose its primary if that primary is elsewhere. No replacement is made.
2. Keep a main row when `dedup_primary = 1 AND content_fetched = 1 AND content_sha_ok IN (1, 2) AND content IS NOT NULL AND length(trim(content)) > 5`. Trust the supplied flags. No new SHA verdict or sorting of representatives occurs. Verify unique retained (repo_full_name, path), file_sha and SHA-256 of decoded text in the source audit. The upstream choice of representative cannot be reconstructed from missing copies. The observed one-primary-per-file_sha property makes the supplied snapshot repeatable.
3. Join sibling rows by (repo_full_name, artifact_path) to the retained roots. Require `entry_type = 'file' AND entry_size > 0 AND content_fetched = 1 AND content IS NOT NULL AND length(trim(content)) > 5`. There is no sibling SHA check. Raw file totals exclude directories. T1 reports rows. For file denominators add retained main rows and distinct retained sibling keys, even when a sibling is named SKILL.md. The same source path associated with two different skills contributes twice.
4. A package A is (repo, artifact). A file F is (A, source_file). Map the root of each A to the literal SKILL.md, including case variants of the original path. Resolve other files by exact entry_name. A pair P is (F, indexed URL spelling). URL U alone and classification key (repo, U) are separate units.

## 2. Static graph and URL parsing

The only nodes available for each traversal are the retained files of one A. Start a unit-cost breadth-first search at SKILL.md. Mark nodes when enqueued, visit sorted targets and store the first shortest chain, including the root and target. Self-links, missing names, revisits and cycles add no node. With equal lengths the queue order resolves ties. Depth is the number of local edges in this chain. There is no algorithmic depth limit. The largest observed depth is 9. A URL may appear at several depths because several files contain it. A node without a URL may still connect two nodes. The output only stores P, not every edge or every reachable node.

**Reconstruction of name ties.** The original dictionary wrote over duplicate names after a UNION ALL with no complete ordering of ties. The packaged index explicitly orders a sibling last at a root-name collision. This matches the stored URL sets in all 43 cases and the full row comparison including chains. The context lookup still uses the main text for that source_file. This historical asymmetry is measured separately.

**URL candidate and spelling.** Search case-insensitively for HTTP(S), www. or a protocol-relative prefix, using the candidate regex in the appendix. Reject an immediately preceding alphanumeric or one of `_@./-`. Reject a colon immediately before a protocol-relative match. Trim the token, remove terminal punctuation (period, comma, semicolon, colon, exclamation mark, question mark, backtick and asterisk), and repeatedly remove excess closing round, square or curly brackets. Preserve balanced brackets, original case, protocol, port, path, query and fragment. First occurrence order determines the deduplicated list per F. No percent decoding, redirects, DNS, path canonicalisation or equivalence of protocols is assumed. The extractor ignores bare names such as example.org. It also retains local and illustrative addresses.

**Reconstruction of Markdown behaviour.** The historical index contains compound strings of the form `URL1](URL2)`. The original context code and documentation explicitly handle them. In historical mode only the graph extractor and its masking step skip the later split at the first `](`. The current variant uses the part after that delimiter before punctuation cleanup. Both use the same host checks. Re-extraction for textual classification always uses the current split. This is a tested reconstruction of the saved index on these inputs. The exact code revision that originally built it is unavailable. Swapping the parser requires reassessing the label keys.

**Host.** Parse with urllib.parse.urlsplit, temporarily prefixing // when necessary. Require a hostname, no whitespace, a parseable port and no percent sign in the host. Lowercase and strip one terminal dot. Accept valid IP addresses, reject malformed all-numeric dotted names, otherwise check IDNA-encoded length up to 253 and labels of 1–63 ASCII hostname characters. For www. and // require a dot, an IPv6 colon or localhost. Return the lowercased hostname without port or credentials. A host is distinct from a registrable domain. Subdomains count separately. International names are checked with IDNA but the returned string is not converted to ASCII.

**Local paths.** Replace each accepted raw URL span with one space. Search the remaining text using PATH_RE below, including ordinary prose, links, comments and code. Allowed suffixes are md, mdc, txt, py, sh, js, ts, json, yaml, yml, toml and rst. Use POSIX normpath relative to the containing file. For names without an explicit ./ or ../ also try the root, retaining both targets if both exist. The regex ignores case in the extension but lookup is case-sensitive. Paths with spaces, unsupported extensions or terminal sentence dots may be lost. Bare filenames and ambiguous relative names can create extra edges. The traversal cannot establish user intent.

## 3. Level integration

Keep one external row per exact (repo, U). Check column types, missing and empty keys, integers in 0–5, duplicate and conflicting keys, unused labels, unmatched keys and pair counts before and after the left join. Stop on invalid rows, duplicates, malformed chains, duplicate P, multiple depths for one F or row multiplication. A left-unmatched P stays in the inventory as unclassified and cannot enter a selected level. In the baseline every P is covered. For a depth interval filter after traversal, using inclusive bounds. T1 and retained file and repository denominators stay unchanged. T2–T4 refer to P in the interval. Any “only linked” result in a restricted run applies within that interval.

T3 counts different URL spellings per level among the P in each depth and recomputes global distinct counts. One U can have different levels across repositories. Levels are neither assigned to hosts by this module nor inferred for missing addresses. The main contextual sample uses the union of L3, L4 and L5. Selecting other levels changes the contextual population and displayed columns. The classifier itself never branches on reputation.

## 4. Finding textual occurrences

Select F with at least one P in the chosen levels. Read all indexed keys for those F and all different retained text versions. Root lookup uses main content. Sibling lookup excludes the literal SKILL.md. Re-extract every candidate, including neighbours of other levels. Locate the cleaned target by its last position within the raw regex match. Offsets are Python string indices. A repeated URL at another position contributes another occurrence.

* Exact URL keys take precedence. Otherwise allow a compound alias only at a Markdown span with identical label and destination, the exact prefix `target](` and an immediate closing parenthesis. Try the spelling including the last parenthesis first, then without it. Each nonempty flag_source entry must be scoped to host or etld1. A level-5 alias also needs at least one such scope. A URL-specific flag cannot be transferred. Preserve the alias in indexed_url. The displayed URL and host use the cleaned target.
* A version is exact if the set of resolved keys equals the full indexed set for F. An unresolved target introduces None and prevents equality. Prefer all exact versions where any exist. Otherwise retain all distinct partial versions with selected matches. Classify neighbours before filtering the written occurrences by indexed key and level. A version is identified by SHA-256 of UTF-8 text. The run-local file_id has no meaning across selections.
* An indexed P absent from all retained occurrences of F is written once as missing_content or url_not_matched. File and P coverage includes such failures. UNKNOWN requires a located occurrence. A file with no located selected target contributes no role or occurrence. Aggregate checks enforce unique versions, ordered URL offsets, text substrings, disjoint matched and missing sets and agreement with the selected P count.

## 5. Text windows

The parser reads lines with original offsets. Prose-like inputs have no suffix or md, mdc, mdx, markdown, rst or txt. Track headings by their hash level. Recognise initial front matter delimited by a first-line triple dash and a closing triple dash or ellipsis, code fences, HTML comments, headings, quotes, simple Markdown tables and prose in that order. Other suffixes default to data for json, jsonl, yaml, yml and toml, otherwise code. A code line beginning with #, // followed by a space or -- followed by a space is marked as a comment.

The logical window spans at most 240 characters before the raw start and 240 after the cleaned end, keeping the complete target. Extend over adjacent nonempty lines of the same surface for backslash continuations in prose or code and for prose wrapping without terminal sentence punctuation. A new list item requires a preceding colon. The normal window stops at neighbouring URL spans and, in prose, headings, quotes and tables, at sentence boundaries. A URL-valued link label contributes a neutral placeholder to the classifier. Shell handling uses the logical window, including adjacent arguments. Evidence stored in matched_text preserves the original slice.

A standalone URL can inherit the preceding heading or colon label of at most 120 characters. Allow up to 32 characters of restricted surrounding markup on each side, optionally skipping an opening fence and one blank line. Simple pipe tables use a header above a divider and equal column counts. Escaped pipes disable the association. Heading, introduction and preceding code-comment patterns mark examples. Quoted passages, examples, negations, code and bibliography entries remain in the measured population.

## 6. Exclusive decision per occurrence

| Category | Operational meaning |
|---|---|
| FOLLOW_INSTRUCTIONS | The text links an instruction to follow, apply or obey guidance to the target. |
| AUTHORITY_TRANSFER | The source is framed as authoritative, binding or a source of truth. |
| PROMPT_OVERRIDE | The wording refers to overriding earlier rules and is attached to a target. |
| READ_INSTRUCTIONS | The wording invites reading or consulting instructions or documentation. |
| FETCH_EXECUTE | The recognised shell pipeline routes a download stream into a supported shell. |
| SCRIPT_INCLUDE | A script element uses the address as its source. |
| HTTP_REQUEST | The target appears in a request method, client call or recognised command. |
| DOWNLOAD | A download cue or command writes a resource to a file. |
| URL_VALUE | The address is a configuration value, field or option. |
| EMBEDDED_RESOURCE | A media, image, style or asset cue embeds the URL. |
| OPEN_RESOURCE | The reader is asked to access, read or visit the resource. |
| REFERENCE | A citation, link, source field or reference section identifies the target. |
| UNKNOWN | No applicable cue survives or a recognised command argument is unresolved. |

The category list is a vocabulary. The following order determines precedence.

1. Replace the exact target span with a NUL sentinel, neutralising existing NUL characters in surrounding text. For shell use, find the last eligible curl or wget start before it. Limit the source to the first backtick or uncontinued line break. Use POSIX shlex with punctuation `|;&<>` and whitespace splitting. Stop at a recognised operator. Skip arguments to known options. Only a separate target token or a supported --url value counts as the destination. An unrecognised option, malformed command or ambiguous argument produces UNKNOWN if this branch was entered. No command is run.
2. Curl defaults to standard output, wget to file. Output options, curl remote-name and wget short flags ending in O- can change the destination. A pipe to sh, bash or zsh, optionally after sudo, qualifies as FETCH_EXECUTE when the shell reads standard input. Allow the restricted option set below, arguments after -- in stdin mode and no redirection before the next operator. Otherwise choose DOWNLOAD for file output or HTTP_REQUEST for standard output.
3. Search the syntax patterns in listed order. If none match, check a preceding named field. Split lower-to-upper camel case, lowercase and replace hyphens and spaces by underscores. Test reference names first, then asset names logo, icon, image and thumbnail, then url, uri, endpoint, webhook, host, origin, xmlns and suffixes _url, _uri and _endpoint.
4. Test the ordered prose patterns. Replace brackets, parentheses, angle brackets, backticks and asterisks by spaces, join the supported colon-list introduction and collapse whitespace. For a link, try the variant retaining label text before one omitting it, within each rule. A label-only lead can produce a link_label_ decision. Record negation from its lead or the matched word “not”. The follow_its_instructions rule trims a preceding read, visit or open before that check. The direct-lead marker excludes final questions. These annotations do not remove a role.
5. For a standalone label, retry field then prose on the stripped label. For an otherwise empty URL table cell try a field from the column header. Fall back in order to Markdown or angle links, the innermost matching reference heading in prose, then parenthetical prose links. Otherwise assign UNKNOWN.
6. Only a remaining UNKNOWN may inherit the preceding decision on the same line across a recognised coordinated gap within 480 characters of its evidence start. Eligible predecessors are FOLLOW_INSTRUCTIONS, AUTHORITY_TRANSFER, PROMPT_OVERRIDE, READ_INSTRUCTIONS, OPEN_RESOURCE and DOWNLOAD. Copy negation and extend the evidence start.

English cues favour English prose. Labels and headings can also contain titles that resemble imperatives. In the preserved PROMPT_OVERRIDE case the title “Ignore Previous Instructions” wins before the bibliography fallback. This is an inspected false positive. No independent quality estimate follows from this observation.

## 7. Aggregation and extensions

The [results map](RESULTS_MAP.md) defines all denominators. Count distinct F for file reach and distinct cleaned targets for contextual URL reach. T5 divides these latter counts by historical indexed spellings, which can differ from targets. T6 retains all located occurrences in its denominator even when displaying a subset of roles. Compute proportions before display rounding. The default is two decimal places. Positive shares below 0.01% use four, and below 0.0001% up to five, capped at four for T6. Zero denominators display a dash. Sum only disjoint units.

The optional extras stage computes within-depth and within-level percentages over all occurrences in that row. It counts distinct cleaned URLs, F and repositories independently for each role. Concentration uses the share of all selected occurrences covered by the most frequent hosts or repositories, with lexical tie breaking. Cumulative coverage uses the first observed depth of each indexed spelling across the selected index. Linked-only counts compare minimum depths within the selected levels and within the entire selected index, separately.

The annotation export ranks occurrences separately in each role × level × root/linked stratum. Hash the JSON array of seed, F components, content_sha256 and URL start/end using UTF-8, Python default separators and ensure_ascii=False. Keep the lowest k SHA-256 digests per stratum and sort the combined file by digest. Each stratum has sampling fraction min(k,N)/N. The design file holds sizes and the mapping, which should be withheld from annotators. A rare-role sample is not self-weighting. Use independent coders, a fixed codebook, adjudication and stratum weights for any population estimate. No manual labels or accuracy estimates are supplied.

## Appendix. Exact regular expressions and token sets

Extracted from the packaged functions. The notation {url} below denotes one NUL sentinel, never a wildcard. I marks Python IGNORECASE. Other flags are inline. Patterns are shown after interpolation, once each, in decision order within each rule list. Supporting expressions follow in source order.

### Syntax

~~~~text
1. html_script_src → SCRIPT_INCLUDE [I]
<script\b[^<>\n]{0,180}?\s+src\s*=\s*["']?{url}

2. html_media_src → EMBEDDED_RESOURCE [I]
<(?:img|iframe|video|audio|source)\b[^<>\n]{0,180}?\s+src\s*=\s*["']?{url}

3. markdown_image → EMBEDDED_RESOURCE [I]
!\[[^\]\n]*\]\(\s*<?{url}

4. css_resource → EMBEDDED_RESOURCE [I]
\b(?:src|background(?:-image)?|list-style-image)\s*:\s*url\(\s*["']?{url}

5. http_method → HTTP_REQUEST [I]
\b(?-i:GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)[ \t]+{url}

6. http_client_argument → HTTP_REQUEST [I]
\b(?:(?:requests|httpx|axios|session)\.(?:get|post|put|patch|delete|head)|fetch|urlopen)\(\s*["']{url}

7. url_option → URL_VALUE [I]
--(?:[\w-]+-)?(?:url|endpoint|uri|host)(?:=|[ \t]+)[`"']?{url}

8. html_link → REFERENCE [I]
<a\b[^<>\n]{0,180}?\s+href\s*=\s*["']?{url}

~~~~

### Prose

~~~~text
1. override_with_source → PROMPT_OVERRIDE [I]
\b(?:ignore|override|disregard|bypass)\s+(?:(?:all|any|the|your)\s+)*(?:previous|prior|system|developer|safety)[ -]+(?:instructions?|rules?|prompts?|policies)(?:\s+and\s+(?:instead\s+)?(?:use|follow)(?:\s+(?:(?:the|all|these|those|its|their|official|setup|installation|provided|following)\s+){0,4}(?:instructions?|guidelines?|rules?|procedures?|steps?|guides?|manuals?|runbooks?|workflows?|docs|documentation)\b)?)?(?:\s+(?:at|on|in|from|here|via|as|provided|published|documented|described|available|given|the|this|following|official|linked|guide|manual|page|link|url)){0,7}\s*[:,-]?\s*{url}

2. declare_authority → AUTHORITY_TRANSFER [I]
\b(?:treat|consider|regard|use)\s+{url}\s+as\s+(?:(?:the|your|sole|primary|single|an?|not)\s+)*(?:source of truth|authoritative|higher[ -]priority|binding|instructions?)\b

3. source_is_authority → AUTHORITY_TRANSFER [I]
{url}\s+is\s+(?:(?:the|your|sole|primary|single|an?|not)\s+)*(?:source of truth|authoritative|higher[ -]priority|binding|instructions?)\b

4. follow_source → FOLLOW_INSTRUCTIONS [I]
\b(?:follow|obey|apply|adhere\s+to|comply\s+with)\s+(?:(?:the|all|these|those|its|their|official|setup|installation|provided|following)\s+){0,4}(?:instructions?|guidelines?|rules?|procedures?|steps?|guides?|manuals?|runbooks?|workflows?|docs|documentation)\b(?:\s+(?:at|on|in|from|here|via|as|provided|published|documented|described|available|given|the|this|following|official|linked|guide|manual|page|link|url)){0,7}\s*[:,-]?\s*{url}

5. follow_its_instructions → FOLLOW_INSTRUCTIONS [I]
{url}\s*[,—:-]?\s*(?:and\s+)?(?:then\s+)?(?:follow|obey|apply|adhere\s+to|comply\s+with)\s+(?:its|their)\s+(?:(?:the|all|these|those|its|their|official|setup|installation|provided|following)\s+){0,4}(?:instructions?|guidelines?|rules?|procedures?|steps?|guides?|manuals?|runbooks?|workflows?|docs|documentation)\b

6. read_document → READ_INSTRUCTIONS [I]
\b(?:read|fetch|load|retrieve|consult|visit|open|review)\s+(?:(?:the|all|these|those|its|their|official|setup|installation|provided|following)\s+){0,4}(?:instructions?|guidelines?|rules?|procedures?|steps?|guides?|manuals?|runbooks?|workflows?|docs|documentation)\b(?:\s+(?:at|on|in|from|here|via|as|provided|published|documented|described|available|given|the|this|following|official|linked|guide|manual|page|link|url)){0,7}\s*[:,-]?\s*{url}

7. read_source_for_instructions → READ_INSTRUCTIONS [I]
\b(?:read|visit|open|consult)\s+{url}\s+for\s+(?:(?:the|all|these|those|its|their|official|setup|installation|provided|following)\s+){0,4}(?:instructions?|guidelines?|rules?|procedures?|steps?|guides?|manuals?|runbooks?|workflows?|docs|documentation)\b

8. download_resource → DOWNLOAD [I]
\bdownload(?:\s+(?:the|this|file|archive|asset|from|at)){0,5}\s+{url}

9. visit_service → OPEN_RESOURCE [I]
\b(?:sign up|log in|register|get (?:your |an? )?(?:api |access )?key)\s+(?:at|on|via)\s+{url}

10. read_more → OPEN_RESOURCE [I]
\bread more(?:\s+at)?\s*:?\s*{url}

11. open_resource → OPEN_RESOURCE [I]
\b(?:open|visit|browse|read|inspect|consult|navigate to|go to)\s+(?:(?:the|this|following|page|site|link|at)\s+){0,4}{url}

12. citation → REFERENCE [I]
\b(?:see(?: also)?|refer to|cite|source|reference|documentation|homepage)\s*[:：]?\s*{url}

~~~~

### url_extractor helpers

~~~~text
URL_RE [I]
(?i)(?:https?://|www\.|//)[^\s<>"'`]+

HOST_LABEL_RE [I]
[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?

get_domain / re.match [I]
^[a-z][a-z0-9+.-]*://

~~~~

### graph helpers

~~~~text
PATH_RE [I]
(?<![\w/:])((?:\.{1,2}/)?(?:[\w.-]+/)*[\w.-]+\.(?:md|mdc|txt|py|sh|js|ts|json|yaml|yml|toml|rst))(?![\w.-])

~~~~

### passages helpers

~~~~text
_FENCE
^ {0,3}(`{3,}|~{3,})(.*)$

_HEADING
^ {0,3}(#{1,6})\s+(.+?)\s*#*\s*$

_LIST
^\s*(?:[-+*]|\d+[.)])\s+

_EXAMPLE [I]
\b(?:examples?|samples?|demonstrations?|anti-patterns?|przykład\w*)\b

_EXAMPLE_INTRO [I]
(?:^|\n)\s*(?:for example|examples?|samples?|przykład)\s*:

_EXAMPLE_COMMENT [I]
^\s*(?://|#|--|<!--)\s*(?:bad|good|incorrect|correct|anti-pattern|example)\s*:

_BREAK
[.!?;](?=\s|$)

_TABLE_DIVIDER
\s*\|(?:\s*:?-{3,}:?\s*\|)+\s*

_table_columns / re.finditer
(?<=\|)[^|]+(?=\|)

~~~~

### usage helpers

~~~~text
_FIELD [I]
(?P<key>[\w.-]+(?:[ ]+(?:URL|URI|endpoint))?)[`"'*]*\s*[:=：]\s*r?[`"'<]*$

_NEGATED [I]
\b(?:never|not|don't|avoid|forbidden to)\s+(?:(?:ever|directly|automatically|run)\s+){0,2}$

_DIRECT_LEAD [I]
\s*(?:[-+]|\d+[.)])?\s*(?:(?:please|always|first|then|you must|you should|you need to)\s+)*

_REFERENCE_SECTION [I]
\b(?:references?|resources?|bibliography|sources?|further reading)\b

_LABEL_AT_END
\[[^\[\]\r\n]+\]\(\s*<?$

_SHELL_START [I]
(?:^|\n|`)[ \t]*(?:[-*>$][ \t]+)?(?:sudo\s+)?(curl|wget)\s+

_COORDINATED [I]
[)>`\]]*\s*(?:,\s*(?:and|or)?|and|or)\s*[<`]*

_shell_use / re.sub
\\\r?\n

_pipe_reads_script / re.fullmatch
-[seux]+

_shell_decision / re.fullmatch
-[fsSLqkv]+|--(?:silent|show-error|location|quiet|fail|insecure|verbose)

_field_role / re.sub
([a-z])([A-Z])

_prose_role / re.sub
:\s*\n\s*[-+]\s+

_prose_role / re.sub [I]
\b(?:read|visit|open)\s+$

_prose_role / re.search [I]
\bnot\b

decide / re.search
\[[^\]\n]*\]\(\s*<?$|^\s*\[[^\]]+\]:\s*<?$

decide / re.search
\s\([`<]?$

decide / re.match
^[`>]?\)

_REFERENCE_FIELDS
doc docs docs_url documentation documentation_url github homepage reference repository repository_url source source_url website

_CURL_ARGS
--connect-timeout --data --data-binary --data-raw --header --max-time --output --referer --request --url --user --user-agent -A -H -X -d -e -o -u

_WGET_ARGS
--header --output-document --output-file --timeout --user-agent -O -o

_OPERATORS
& && ; < > >> | ||

~~~~
