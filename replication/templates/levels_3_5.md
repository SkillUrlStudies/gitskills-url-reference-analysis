# GitSkills — the role of URLs in instructions for agents

A `SKILL.md` file describes the agent's task. It can also point to a local guide that sends the reader on to a page with instructions. In the studied collection **{{only_pct}} of distinct addresses were found exclusively in bundled files**. An analysis of the main file alone would miss all of these references.

## 1. Aim and research questions

We study where URLs occur in GitSkills packages and what role the text assigns to them. We reconstruct the paths recorded in the files. The agent's behaviour after opening a resource is outside the scope of the measurement.

1. What share of addresses can only be found after moving on to bundled files?
2. How do the numbers of reachable addresses, files and repositories change with depth?
3. How often does the text next to addresses from groups L3–L5 point to a source, recommend applying instructions, or treat the source as binding?

### Corpus preparation

For every group of main files with the same content hash, the representative designated by GitSkills was used. Fetched content and an accepted SHA check status were required. Bundled files with a positive size and fetched content were added. After trimming surrounding whitespace, the text in both groups had to be longer than five characters.

{{T1}}

The analysis covered **{{files}} files in {{repos}} repositories**. A bundled file was counted within its skill. {{directory_rows}} directory entries were omitted. The results in the following tables refer to the corpus selected this way.

## 2. How many addresses do bundled files reveal?

From every main file the recognised references to files in the same package were followed. Every address was recorded in the index once per file. Five repetitions of an address in one file give one **file–URL pair**, and the same address in two files gives two pairs.

{{T2}}

The index contains **{{only}} addresses reachable only through bundled files**. Distinctness refers to the spelling of the address in the index. The host row counts hosts without a port, including separate subdomains, IP addresses and `localhost`. Example URLs are included as well.

### Reference depth

Depth is the smallest number of hops from the main file to the file with the address. For the path `SKILL.md → guide.md → config.md` the addresses in these files have depth 0, 1 and 2 respectively.

The percentages below refer to {{urls}} distinct URLs, {{files}} files and {{repos}} repositories. The last two denominators also include files and repositories without any recognised address.

The trust ratings come from a separate study by the team. **L3** covers platforms with content from other users, **L4** addresses of undetermined reputation, and **L5** addresses flagged by threat sources. Each of these columns counts the distinct URLs with the given rating. An L5 rating alone does not establish that the skill is vulnerable.

{{T3}}

An address and a repository can appear at several depths. In the "Total" row each of them is counted once. The rating applies to a repository–URL pair. The index holds **{{repo_urls}} such pairs**. For {{multi}} addresses the level differs between repositories once the full L0–L5 scale is taken into account.

### Where do the references concentrate?

In total **{{near_pct}} of the file–URL pairs** are in the main file or one hop away in a bundled file. Longer paths are rarer but reach depth {{deepest}}. In this table each of the {{pairs}} pairs belongs to one row.

{{T4}}

## 3. What role does an address play in the text?

"Read the guide" and "follow the guide" assign different roles to the same source. For addresses from groups L3–L5 we therefore analysed **every occurrence in the text separately**, including repetitions within one file.

Of the {{selected}} selected file–URL pairs, {{matched}} were found in the content. For {{missed}} pairs ({{missed_pct}}) no match was established. The shares of files, repositories, addresses and hosts refer to the corresponding sets in the index. The "Of which" rows split the analysed occurrences by their place in the package.

{{T5}}

### From a reference to an instruction

The classifier checked the syntax of commands and code, document fields, English phrases around the address, and labels and headings. The rules have a fixed order. Every occurrence received one of 13 roles. When no sufficient cue was found, `UNKNOWN` was assigned. The percentages refer to all {{n}} occurrences in groups L3–L5.

{{T6}}

Most often a reference or source was recognised ({{ref_pct}}). The rules identified **{{read}} occurrences related to reading instructions, {{follow}} to applying them and {{authority}} to treating the source as binding**. In L5 every script reference ({{script}}) led to a single host, `polyfill.io`.

## 4. Interpretation and limitations

Bundled files clearly widen the set of visible addresses. The scale depends on the choice of representative, the availability of files and the effectiveness of path recognition. Copies of the same instruction can have different local dependencies. In the historical index some Markdown links join the label and the target into one string. Counting such spellings as separate addresses affects the results and makes matching to the text harder.

For {{unknown_pct}} of occurrences the role remained undetermined. The language patterns favour English, and examples and quotations can resemble instructions. The only `PROMPT_OVERRIDE` hit came from the title "Ignore Previous Instructions" in a bibliography. It was left in the table as the classifier's result. Confirming a delegation of authority requires a review of the context, and checking the agent's reaction requires a separate experiment.

### Reproduction

In the package directory the command `python -B run_pipeline.py report` rebuilds the tables from the verified intermediate results. The `full` mode starts from the source version of GitSkills and the external L ratings. The instructions and the sources of the results are described in `README.md` and `docs/RESULTS_MAP.md`.
