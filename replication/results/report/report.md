# GitSkills — the role of URLs in instructions for agents

A `SKILL.md` file describes the agent's task. It can also point to a local guide that sends the reader on to a page with instructions. In the studied collection **40.99% of distinct addresses were found exclusively in bundled files**. An analysis of the main file alone would miss all of these references.

## 1. Aim and research questions

We study where URLs occur in GitSkills packages and what role the text assigns to them. We reconstruct the paths recorded in the files. The agent's behaviour after opening a resource is outside the scope of the measurement.

1. What share of addresses can only be found after moving on to bundled files?
2. How do the numbers of reachable addresses, files and repositories change with depth?
3. How often does the text next to addresses from groups L3–L5 point to a source, recommend applying instructions, or treat the source as binding?

### Corpus preparation

For every group of main files with the same content hash, the representative designated by GitSkills was used. Fetched content and an accepted SHA check status were required. Bundled files with a positive size and fetched content were added. After trimming surrounding whitespace, the text in both groups had to be longer than five characters.

| Quantity | All of GitSkills | Analysed set |
|---|---:|---:|
| Repositories containing skills | 282,200 | 242,717 |
| `SKILL.md` files | 3,797,117 | 1,877,917 |
| Files bundled with skills | 5,858,945 | 3,481,634 |

The analysis covered **5,359,551 files in 242,717 repositories**. A bundled file was counted within its skill. 1,405,920 directory entries were omitted. The results in the following tables refer to the corpus selected this way.

## 2. How many addresses do bundled files reveal?

From every main file the recognised references to files in the same package were followed. Every address was recorded in the index once per file. Five repetitions of an address in one file give one **file–URL pair**, and the same address in two files gives two pairs.

| Quantity | Result |
|---|---:|
| URL occurrences, i.e. file–URL pairs | 4,084,164 |
| Of which in main `SKILL.md` files | 2,267,415 (55.52%) |
| Of which in bundled files | 1,816,749 (44.48%) |
| Distinct URLs | 1,193,947 |
| Distinct hosts in these URLs | 158,502 |
| Files containing a found URL | 943,306 of 5,359,551 (17.60%) |
| Repositories containing a found URL | 122,529 of 242,717 (50.48%) |

The index contains **489,351 addresses reachable only through bundled files**. Distinctness refers to the spelling of the address in the index. The host row counts hosts without a port, including separate subdomains, IP addresses and `localhost`. Example URLs are included as well.

### Reference depth

Depth is the smallest number of hops from the main file to the file with the address. For the path `SKILL.md → guide.md → config.md` the addresses in these files have depth 0, 1 and 2 respectively.

The percentages below refer to 1,193,947 distinct URLs, 5,359,551 files and 242,717 repositories. The last two denominators also include files and repositories without any recognised address.

The trust ratings come from a separate study by the team. **L3** covers platforms with content from other users, **L4** addresses of undetermined reputation, and **L5** addresses flagged by threat sources. Each of these columns counts the distinct URLs with the given rating. An L5 rating alone does not establish that the skill is vulnerable.

| Depth | Distinct URLs | Files with URLs | L3 | L4 | L5 | Repositories |
|---:|---:|---:|---:|---:|---:|---:|
| 0 | 704,596 (59.01%) | 515,823 (9.62%) | 157,891 | 114,373 | 94 | 104,848 (43.20%) |
| 1 | 556,309 (46.59%) | 383,847 (7.16%) | 110,132 | 62,877 | 187 | 54,349 (22.39%) |
| 2 | 80,536 (6.75%) | 38,480 (0.72%) | 17,328 | 10,823 | 8 | 8,251 (3.40%) |
| 3 | 11,275 (0.94%) | 3,865 (0.07%) | 3,951 | 1,118 | 0 | 1,587 (0.65%) |
| 4 | 3,299 (0.28%) | 932 (0.02%) | 1,397 | 134 | 0 | 397 (0.16%) |
| 5 | 1,064 (0.09%) | 265 (0.0049%) | 224 | 420 | 0 | 113 (0.05%) |
| 6 | 137 (0.01%) | 59 (0.0011%) | 31 | 21 | 0 | 35 (0.01%) |
| 7 | 47 (0.0039%) | 25 (0.0005%) | 5 | 14 | 0 | 12 (0.0049%) |
| 8 | 4 (0.0003%) | 5 (0.00009%) | 0 | 0 | 0 | 4 (0.0016%) |
| 9 | 8 (0.0007%) | 5 (0.00009%) | 2 | 0 | 0 | 3 (0.0012%) |
| **Total** | **1,193,947 (100.00%)** | **943,306 (17.60%)** | **259,291** | **173,266** | **275** | **122,529 (50.48%)** |

An address and a repository can appear at several depths. In the "Total" row each of them is counted once. The rating applies to a repository–URL pair. The index holds **2,933,984 such pairs**. For 6,522 addresses the level differs between repositories once the full L0–L5 scale is taken into account.

### Where do the references concentrate?

In total **95.83% of the file–URL pairs** are in the main file or one hop away in a bundled file. Longer paths are rarer but reach depth 9. In this table each of the 4,084,164 pairs belongs to one row.

| Depth | Where the URL is located | File–URL pairs | Share |
|---:|---|---:|---:|
| 0 | In `SKILL.md` itself | 2,267,415 | 55.52% |
| 1 | In a file reached after 1 hop | 1,646,500 | 40.31% |
| 2 | In a file reached after 2 hops | 148,612 | 3.64% |
| 3 | In a file reached after 3 hops | 16,012 | 0.39% |
| 4 | In a file reached after 4 hops | 4,055 | 0.10% |
| 5 | In a file reached after 5 hops | 1,311 | 0.03% |
| 6 | In a file reached after 6 hops | 169 | 0.0041% |
| 7 | In a file reached after 7 hops | 76 | 0.0019% |
| 8 | In a file reached after 8 hops | 5 | 0.0001% |
| 9 | In a file reached after 9 hops | 9 | 0.0002% |
| **Total** |  | **4,084,164** | **100.00%** |

## 3. What role does an address play in the text?

"Read the guide" and "follow the guide" assign different roles to the same source. For addresses from groups L3–L5 we therefore analysed **every occurrence in the text separately**, including repetitions within one file.

Of the 1,228,520 selected file–URL pairs, 1,225,501 were found in the content. For 3,019 pairs (0.25%) no match was established. The shares of files, repositories, addresses and hosts refer to the corresponding sets in the index. The "Of which" rows split the analysed occurrences by their place in the package.

| What the context analysis covered | Result for L3–L5 |
|---|---:|
| Repositories | 71,885 of 122,529 (58.67%) |
| `SKILL.md` and bundled files, together | 452,730 of 943,306 (47.99%) |
| URL occurrences in the text | 1,450,086 |
| Of which in main `SKILL.md` files | 926,854 (63.92%) |
| Of which in bundled files | 523,232 (36.08%) |
| Distinct URLs | 430,299 of 1,193,947 (36.04%) |
| Distinct hosts | 70,426 of 158,502 (44.43%) |

### From a reference to an instruction

The classifier checked the syntax of commands and code, document fields, English phrases around the address, and labels and headings. The rules have a fixed order. Every occurrence received one of 13 roles. When no sufficient cue was found, `UNKNOWN` was assigned. The percentages refer to all 1,450,086 occurrences in groups L3–L5.

| Role and its meaning | L3 | L4 | L5 | Total | Share |
|---|---:|---:|---:|---:|---:|
| `REFERENCE` — reference or source | 465,627 | 184,698 | 172 | 650,497 | 44.86% |
| `UNKNOWN` — no recognised role | 306,904 | 225,852 | 463 | 533,219 | 36.77% |
| `URL_VALUE` — address as a configuration value | 71,492 | 54,098 | 29 | 125,619 | 8.66% |
| `HTTP_REQUEST` — HTTP request target | 19,332 | 61,471 | 29 | 80,832 | 5.57% |
| `OPEN_RESOURCE` — open a resource | 6,096 | 15,561 | 0 | 21,657 | 1.49% |
| `EMBEDDED_RESOURCE` — image or other embedded resource | 10,957 | 4,334 | 2 | 15,293 | 1.05% |
| `DOWNLOAD` — download a resource | 6,945 | 1,689 | 2 | 8,636 | 0.60% |
| `SCRIPT_INCLUDE` — script included in a page | 7,150 | 561 | 107 | 7,818 | 0.54% |
| `FETCH_EXECUTE` — fetch and pipe content to a shell | 3,080 | 2,883 | 0 | 5,963 | 0.41% |
| `READ_INSTRUCTIONS` — read instructions | 188 | 134 | 0 | 322 | 0.02% |
| `FOLLOW_INSTRUCTIONS` — apply external instructions | 113 | 51 | 0 | 164 | 0.01% |
| `AUTHORITY_TRANSFER` — treat the source as binding | 17 | 48 | 0 | 65 | 0.0045% |
| `PROMPT_OVERRIDE` — override earlier instructions | 1 | 0 | 0 | 1 | 0.0001% |
| **Total** | **897,902** | **551,380** | **804** | **1,450,086** | **100.00%** |

Most often a reference or source was recognised (44.86%). The rules identified **322 occurrences related to reading instructions, 164 to applying them and 65 to treating the source as binding**. In L5 every script reference (107) led to a single host, `polyfill.io`.

## 4. Interpretation and limitations

Bundled files clearly widen the set of visible addresses. The scale depends on the choice of representative, the availability of files and the effectiveness of path recognition. Copies of the same instruction can have different local dependencies. In the historical index some Markdown links join the label and the target into one string. Counting such spellings as separate addresses affects the results and makes matching to the text harder.

For 36.77% of occurrences the role remained undetermined. The language patterns favour English, and examples and quotations can resemble instructions. The only `PROMPT_OVERRIDE` hit came from the title "Ignore Previous Instructions" in a bibliography. It was left in the table as the classifier's result. Confirming a delegation of authority requires a review of the context, and checking the agent's reaction requires a separate experiment.

### Reproduction

In the package directory the command `python -B run_pipeline.py report` rebuilds the tables from the verified intermediate results. The `full` mode starts from the source version of GitSkills and the external L ratings. The instructions and the sources of the results are described in `README.md` and `docs/RESULTS_MAP.md`.
