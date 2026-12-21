# GitSkills — the role of URLs in instructions for agents

A `SKILL.md` file can point to a local guide that sends the agent on to instructions on the web. How many of these references are missed when only the main file is analysed?

In the studied collection **{{only_pct}} of distinct addresses occur exclusively in bundled files**. In 377 of the 122,498 repositories covered by the text analysis (0.31%) the rules detected a suggestion to apply instructions from another source or to treat it as binding. In **139 of those 377 repositories (36.87%)** such wording appeared only in bundled files.

## 1. Aim and research questions

We study where the references written in skill files lead and what role they play in the text. The analysis covers every address classification level, from L0 to L5. The file contents let us reconstruct the possible paths, but we do not know which resources an agent would actually open while working.

1. How many new addresses do we find by following successive references to local files?
2. How often does the text next to an address recommend reading instructions, applying them, or treating the source as binding?
3. How does the picture of these instructions change when the analysis is extended from levels L3–L5 to the full scale?

### Corpus preparation

From every group of main files with the same content hash we took the representative designated by GitSkills. We required fetched content and an accepted SHA check status. We added bundled files with a positive size and fetched content. After trimming surrounding whitespace, the text in both groups had to be longer than five characters.

{{T1}}

The analysis covered **{{files}} files in {{repos}} repositories**. A bundled file is counted within its skill. The summary omits {{directory_rows}} entries that describe directories. Copies of the same instruction can have different local dependencies, so the following results refer to the selected representatives.

## 2. How many addresses do bundled files reveal?

From every main file we followed the recognised references to files in the same package. Every address was recorded in the index once per file. Five repetitions of an address in one file give one **file–URL pair**, and the same address in two files gives two pairs.

{{T2}}

The main files alone contain 704,596 distinct addresses. Bundled files add another **{{only}}**. Distinctness means a different spelling of the address in the index. The host row counts hosts without a port, including separate subdomains, IP addresses and `localhost`. Example addresses are included as well.

### Reference depth and address rating

**Depth** is the smallest number of hops from the main file to the file with the address. For the path `SKILL.md → guide.md → config.md` the addresses in these files have depth 0, 1 and 2 respectively.

**Level L** describes the rating of an address in a given repository. The classification was supplied by the team studying the origin and reputation of addresses.

- **L0** covers local, reserved and example addresses, and **L1** references to the skill's own repository or to repositories of the same owner.
- **L2** covers established services according to the Tranco ranking, and **L3** platforms with content from other users.
- **L4** covers addresses of undetermined reputation, and **L5** addresses flagged by threat sources. An L5 rating alone does not establish that the skill is vulnerable.

An address can lead to the skill's own repository or serve as an example. The mere presence of an instruction next to a URL therefore does not prove that control is handed to a third party.

The columns L0–L5 give the number of distinct addresses at each level. The percentages in the remaining columns refer to {{urls}} distinct URLs, {{files}} files and {{repos}} repositories. The last two denominators also include files and repositories without any recognised address.

{{T3}}

The same address or repository can appear at several depths. In the "Total" row every object is counted once in a given column. The index holds **{{repo_urls}} repository–URL pairs**. For {{multi}} addresses the rating differs between repositories, so adding the columns L0–L5 can count the same address more than once.

### How many hops are enough to find most addresses?

The main files hold 59.01% of all distinct addresses. Including the files reached by one reference raises the coverage to **95.10%**, and two hops raise it to **99.30%**. Every address is counted here at the first depth at which it appeared anywhere in the collection.

The table below shows the distribution of the {{pairs}} file–URL pairs. Every pair belongs to one row. Depths 0 and 1 together hold **{{near_pct}} of the pairs**. The deepest files with addresses need {{deepest}} hops.

{{T4}}

## 3. What role does an address play in the text?

"Read the guide" and "follow the guide" assign different roles to the same source. We therefore now count **every occurrence of an address in the text separately**, including repetitions within one file.

Of the {{selected}} file–URL pairs we matched {{matched}} to the text. {{missed}} pairs ({{missed_pct}}) remained unmatched. The older index sometimes joined the label of a Markdown link to its target. The text analysis recognises the target itself, so the number of distinct addresses can change. The comparison is based on the counts from the index.

{{T5}}

### From a reference to an instruction

The classifier checks code syntax, document fields, English phrases next to the address, labels and headings. Rules in a fixed order assign each occurrence one of 13 roles. When no cue is found, the result is `UNKNOWN`.

The earlier L3–L5 analysis covered 1,450,086 occurrences. L0–L2 add another **{{added}} occurrences ({{added_pct}} of the total)**. The last column gives the share of each role among all {{n}} L0–L5 occurrences.

{{T6}}

Most often the rules recognised a reference or source ({{ref_pct}}). In L5 every script reference ({{script}}) led to a single host, `polyfill.io`.

## 4. When does the text send the reader to instructions?

In {{read}} places the rules detected an instruction to read instructions. In **{{follow}} cases** the text suggested applying the instructions, and in **{{authority}}** treating the source as binding. These last two roles occurred 504 times in total, in 476 files from 377 repositories. 178 of these cues (35.32%) were found in bundled files.

Levels L0–L2 held more such cues (275) than L3–L5 (229). Per 100 thousand URL occurrences, however, they were more frequent at **L3–L5 (15.8)** than at **L0–L2 (8.1)**. In 209 of the 377 repositories all such cues concerned addresses from L0–L2.

For {{unknown_pct}} of occurrences the role remained undetermined. The language patterns were developed for English. They may miss instructions in other languages and misread quotations. The only `PROMPT_OVERRIDE` hit comes from the title "Ignore Previous Instructions" in a bibliography. Confirming a delegation of authority requires a review of the context.

### Reproduction

The README of the package describes how to rebuild this report from the stored results and how to rerun the full L0–L5 analysis.
