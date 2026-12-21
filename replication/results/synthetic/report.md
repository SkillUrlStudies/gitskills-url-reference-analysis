# DEMO — synthetic data

The scope covers levels L3, L4, L5. The configuration and the population restrictions are recorded in run.json. Tables 1–4 describe the selected corpus and index. Tables 5–6 cover textual occurrences. The shares of selected roles refer to all occurrences in the analysed sample. A dash marks a percentage without a denominator.

## Corpus

| Quantity | Before filtering | Analysed set |
|---|---:|---:|
| Repositories containing skills | 5 | 3 |
| `SKILL.md` files | 7 | 3 |
| Files bundled with skills | 7 | 5 |

## Index

| Quantity | Result |
|---|---:|
| URL occurrences, i.e. file–URL pairs | 13 |
| Of which in main `SKILL.md` files | 4 (30.77%) |
| Of which in bundled files | 9 (69.23%) |
| Distinct URLs | 11 |
| Distinct hosts in these URLs | 9 |
| Files containing a found URL | 6 of 8 (75.00%) |
| Repositories containing a found URL | 2 of 3 (66.67%) |

## Depth and levels

| Depth | Distinct URLs | Files with URLs | L3 | L4 | L5 | Repositories |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 3 (27.27%) | 2 (25.00%) | 2 | 1 | 0 | 2 (66.67%) |
| 1 | 5 (45.45%) | 2 (25.00%) | 1 | 4 | 0 | 2 (66.67%) |
| 2 | 2 (18.18%) | 1 (12.50%) | 1 | 1 | 0 | 1 (33.33%) |
| 3 | 2 (18.18%) | 1 (12.50%) | 1 | 0 | 1 | 1 (33.33%) |
| **Total** | **11 (100.00%)** | **6 (75.00%)** | **5** | **5** | **1** | **2 (66.67%)** |

## File–URL pairs

| Depth | Where the URL is located | File–URL pairs | Share |
|---:|---|---:|---:|
| 0 | In `SKILL.md` itself | 4 | 30.77% |
| 1 | In a file reached after 1 hop | 5 | 38.46% |
| 2 | In a file reached after 2 hops | 2 | 15.38% |
| 3 | In a file reached after 3 hops | 2 | 15.38% |
| **Total** |  | **13** | **100.00%** |

## Contexts

| What the context analysis covered | Result for L3–L5 |
|---|---:|
| Repositories | 2 of 2 (100.00%) |
| `SKILL.md` and bundled files, together | 6 of 6 (100.00%) |
| URL occurrences in the text | 13 |
| Of which in main `SKILL.md` files | 4 (30.77%) |
| Of which in bundled files | 9 (69.23%) |
| Distinct URLs | 10 of 11 (90.91%) |
| Distinct hosts | 9 of 9 (100.00%) |

## Roles

| Role and its meaning | L3 | L4 | L5 | Total | Share |
|---|---:|---:|---:|---:|---:|
| `REFERENCE` — reference or source | 0 | 0 | 0 | 0 | 0.00% |
| `UNKNOWN` — no recognised role | 1 | 2 | 0 | 3 | 23.08% |
| `URL_VALUE` — address as a configuration value | 1 | 0 | 0 | 1 | 7.69% |
| `HTTP_REQUEST` — HTTP request target | 0 | 1 | 0 | 1 | 7.69% |
| `OPEN_RESOURCE` — open a resource | 0 | 1 | 0 | 1 | 7.69% |
| `EMBEDDED_RESOURCE` — image or other embedded resource | 1 | 0 | 0 | 1 | 7.69% |
| `DOWNLOAD` — download a resource | 0 | 1 | 0 | 1 | 7.69% |
| `SCRIPT_INCLUDE` — script included in a page | 0 | 0 | 1 | 1 | 7.69% |
| `FETCH_EXECUTE` — fetch and pipe content to a shell | 0 | 0 | 0 | 0 | 0.00% |
| `READ_INSTRUCTIONS` — read instructions | 1 | 0 | 0 | 1 | 7.69% |
| `FOLLOW_INSTRUCTIONS` — apply external instructions | 1 | 0 | 0 | 1 | 7.69% |
| `AUTHORITY_TRANSFER` — treat the source as binding | 0 | 1 | 0 | 1 | 7.69% |
| `PROMPT_OVERRIDE` — override earlier instructions | 1 | 0 | 0 | 1 | 7.69% |
| **Total** | **6** | **6** | **1** | **13** | **100.00%** |
