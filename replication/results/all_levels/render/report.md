# GitSkills — the role of URLs in instructions for agents

A `SKILL.md` file can point to a local guide that sends the agent on to instructions on the web. How many of these references are missed when only the main file is analysed?

In the studied collection **40.99% of distinct addresses occur exclusively in bundled files**. In 377 of the 122,498 repositories covered by the text analysis (0.31%) the rules detected a suggestion to apply instructions from another source or to treat it as binding. In **139 of those 377 repositories (36.87%)** such wording appeared only in bundled files.

## 1. Aim and research questions

We study where the references written in skill files lead and what role they play in the text. The analysis covers every address classification level, from L0 to L5. The file contents let us reconstruct the possible paths, but we do not know which resources an agent would actually open while working.

1. How many new addresses do we find by following successive references to local files?
2. How often does the text next to an address recommend reading instructions, applying them, or treating the source as binding?
3. How does the picture of these instructions change when the analysis is extended from levels L3–L5 to the full scale?

### Corpus preparation

From every group of main files with the same content hash we took the representative designated by GitSkills. We required fetched content and an accepted SHA check status. We added bundled files with a positive size and fetched content. After trimming surrounding whitespace, the text in both groups had to be longer than five characters.

| Quantity | All of GitSkills | Analysed set |
|---|---:|---:|
| Repositories containing skills | 282,200 | 242,717 |
| `SKILL.md` files | 3,797,117 | 1,877,917 |
| Files bundled with skills | 5,858,945 | 3,481,634 |

The analysis covered **5,359,551 files in 242,717 repositories**. A bundled file is counted within its skill. The summary omits 1,405,920 entries that describe directories. Copies of the same instruction can have different local dependencies, so the following results refer to the selected representatives.

## 2. How many addresses do bundled files reveal?

From every main file we followed the recognised references to files in the same package. Every address was recorded in the index once per file. Five repetitions of an address in one file give one **file–URL pair**, and the same address in two files gives two pairs.

| Quantity | Result |
|---|---:|
| URL occurrences, i.e. file–URL pairs | 4,084,164 |
| Of which in main `SKILL.md` files | 2,267,415 (55.52%) |
| Of which in bundled files | 1,816,749 (44.48%) |
| Distinct URLs | 1,193,947 |
| Distinct hosts in these URLs | 158,502 |
| Files containing a found URL | 943,306 of 5,359,551 (17.60%) |
| Repositories containing a found URL | 122,529 of 242,717 (50.48%) |

The main files alone contain 704,596 distinct addresses. Bundled files add another **489,351**. Distinctness means a different spelling of the address in the index. The host row counts hosts without a port, including separate subdomains, IP addresses and `localhost`. Example addresses are included as well.

### Reference depth and address rating

**Depth** is the smallest number of hops from the main file to the file with the address. For the path `SKILL.md → guide.md → config.md` the addresses in these files have depth 0, 1 and 2 respectively.

**Level L** describes the rating of an address in a given repository. The classification was supplied by the team studying the origin and reputation of addresses.

- **L0** covers local, reserved and example addresses, and **L1** references to the skill's own repository or to repositories of the same owner.
- **L2** covers established services according to the Tranco ranking, and **L3** platforms with content from other users.
- **L4** covers addresses of undetermined reputation, and **L5** addresses flagged by threat sources. An L5 rating alone does not establish that the skill is vulnerable.

An address can lead to the skill's own repository or serve as an example. The mere presence of an instruction next to a URL therefore does not prove that control is handed to a third party.

The columns L0–L5 give the number of distinct addresses at each level. The percentages in the remaining columns refer to 1,193,947 distinct URLs, 5,359,551 files and 242,717 repositories. The last two denominators also include files and repositories without any recognised address.

| Depth | Distinct URLs | Files with URLs | L0 | L1 | L2 | L3 | L4 | L5 | Repositories |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 0 | 704,596 (59.01%) | 515,823 (9.62%) | 83,113 | 37,457 | 316,415 | 157,891 | 114,373 | 94 | 104,848 (43.20%) |
| 1 | 556,309 (46.59%) | 383,847 (7.16%) | 55,364 | 16,534 | 312,808 | 110,132 | 62,877 | 187 | 54,349 (22.39%) |
| 2 | 80,536 (6.75%) | 38,480 (0.72%) | 5,139 | 2,783 | 44,538 | 17,328 | 10,823 | 8 | 8,251 (3.40%) |
| 3 | 11,275 (0.94%) | 3,865 (0.07%) | 761 | 832 | 4,628 | 3,951 | 1,118 | 0 | 1,587 (0.65%) |
| 4 | 3,299 (0.28%) | 932 (0.02%) | 241 | 220 | 1,313 | 1,397 | 134 | 0 | 397 (0.16%) |
| 5 | 1,064 (0.09%) | 265 (0.0049%) | 53 | 30 | 343 | 224 | 420 | 0 | 113 (0.05%) |
| 6 | 137 (0.01%) | 59 (0.0011%) | 12 | 14 | 61 | 31 | 21 | 0 | 35 (0.01%) |
| 7 | 47 (0.0039%) | 25 (0.0005%) | 3 | 5 | 20 | 5 | 14 | 0 | 12 (0.0049%) |
| 8 | 4 (0.0003%) | 5 (0.00009%) | 3 | 0 | 1 | 0 | 0 | 0 | 4 (0.0016%) |
| 9 | 8 (0.0007%) | 5 (0.00009%) | 1 | 0 | 5 | 2 | 0 | 0 | 3 (0.0012%) |
| **Total** | **1,193,947 (100.00%)** | **943,306 (17.60%)** | **126,351** | **53,834** | **587,452** | **259,291** | **173,266** | **275** | **122,529 (50.48%)** |

The same address or repository can appear at several depths. In the "Total" row every object is counted once in a given column. The index holds **2,933,984 repository–URL pairs**. For 6,522 addresses the rating differs between repositories, so adding the columns L0–L5 can count the same address more than once.

### How many hops are enough to find most addresses?

The main files hold 59.01% of all distinct addresses. Including the files reached by one reference raises the coverage to **95.10%**, and two hops raise it to **99.30%**. Every address is counted here at the first depth at which it appeared anywhere in the collection.

The table below shows the distribution of the 4,084,164 file–URL pairs. Every pair belongs to one row. Depths 0 and 1 together hold **95.83% of the pairs**. The deepest files with addresses need 9 hops.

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

"Read the guide" and "follow the guide" assign different roles to the same source. We therefore now count **every occurrence of an address in the text separately**, including repetitions within one file.

Of the 4,084,164 file–URL pairs we matched 4,069,051 to the text. 15,113 pairs (0.37%) remained unmatched. The older index sometimes joined the label of a Markdown link to its target. The text analysis recognises the target itself, so the number of distinct addresses can change. The comparison is based on the counts from the index.

| What the context analysis covered | Result for L0–L5 |
|---|---:|
| Repositories | 122,498 of 122,529 (99.97%) |
| `SKILL.md` and bundled files, together | 942,896 of 943,306 (99.96%) |
| URL occurrences in the text | 4,862,357 |
| Of which in main `SKILL.md` files | 2,704,935 (55.63%) |
| Of which in bundled files | 2,157,422 (44.37%) |
| Distinct URLs | 1,183,033 of 1,193,947 (99.09%) |
| Distinct hosts | 158,350 of 158,502 (99.90%) |

### From a reference to an instruction

The classifier checks code syntax, document fields, English phrases next to the address, labels and headings. Rules in a fixed order assign each occurrence one of 13 roles. When no cue is found, the result is `UNKNOWN`.

The earlier L3–L5 analysis covered 1,450,086 occurrences. L0–L2 add another **3,412,271 occurrences (70.18% of the total)**. The last column gives the share of each role among all 4,862,357 L0–L5 occurrences.

| Role and its meaning | L0 | L1 | L2 | L3 | L4 | L5 | Total | Share |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `REFERENCE` — reference or source | 21,896 | 59,832 | 1,084,544 | 465,627 | 184,698 | 172 | 1,816,769 | 37.36% |
| `UNKNOWN` — no recognised role | 406,152 | 35,096 | 727,413 | 306,904 | 225,852 | 463 | 1,701,880 | 35.00% |
| `URL_VALUE` — address as a configuration value | 175,251 | 4,282 | 403,243 | 71,492 | 54,098 | 29 | 708,395 | 14.57% |
| `HTTP_REQUEST` — HTTP request target | 113,322 | 958 | 106,893 | 19,332 | 61,471 | 29 | 302,005 | 6.21% |
| `OPEN_RESOURCE` — open a resource | 40,077 | 1,239 | 20,386 | 6,096 | 15,561 | 0 | 83,359 | 1.71% |
| `EMBEDDED_RESOURCE` — image or other embedded resource | 7,731 | 959 | 173,375 | 10,957 | 4,334 | 2 | 197,358 | 4.06% |
| `DOWNLOAD` — download a resource | 2,148 | 1,126 | 8,709 | 6,945 | 1,689 | 2 | 20,619 | 0.42% |
| `SCRIPT_INCLUDE` — script included in a page | 1,435 | 13 | 6,291 | 7,150 | 561 | 107 | 15,557 | 0.32% |
| `FETCH_EXECUTE` — fetch and pipe content to a shell | 512 | 1,477 | 6,926 | 3,080 | 2,883 | 0 | 14,878 | 0.31% |
| `READ_INSTRUCTIONS` — read instructions | 26 | 11 | 673 | 188 | 134 | 0 | 1,032 | 0.02% |
| `FOLLOW_INSTRUCTIONS` — apply external instructions | 1 | 12 | 181 | 113 | 51 | 0 | 358 | 0.0074% |
| `AUTHORITY_TRANSFER` — treat the source as binding | 6 | 13 | 62 | 17 | 48 | 0 | 146 | 0.0030% |
| `PROMPT_OVERRIDE` — override earlier instructions | 0 | 0 | 0 | 1 | 0 | 0 | 1 | 0.00002% |
| **Total** | **768,557** | **105,018** | **2,538,696** | **897,902** | **551,380** | **804** | **4,862,357** | **100.00%** |

Most often the rules recognised a reference or source (37.36%). In L5 every script reference (107) led to a single host, `polyfill.io`.

## 4. When does the text send the reader to instructions?

In 1,032 places the rules detected an instruction to read instructions. In **358 cases** the text suggested applying the instructions, and in **146** treating the source as binding. These last two roles occurred 504 times in total, in 476 files from 377 repositories. 178 of these cues (35.32%) were found in bundled files.

Levels L0–L2 held more such cues (275) than L3–L5 (229). Per 100 thousand URL occurrences, however, they were more frequent at **L3–L5 (15.8)** than at **L0–L2 (8.1)**. In 209 of the 377 repositories all such cues concerned addresses from L0–L2.

For 35.00% of occurrences the role remained undetermined. The language patterns were developed for English. They may miss instructions in other languages and misread quotations. The only `PROMPT_OVERRIDE` hit comes from the title "Ignore Previous Instructions" in a bibliography. Confirming a delegation of authority requires a review of the context.

### Reproduction

The README of the package describes how to rebuild this report from the stored results and how to rerun the full L0–L5 analysis.
