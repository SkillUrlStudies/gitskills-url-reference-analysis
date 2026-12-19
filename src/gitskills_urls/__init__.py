"""GitSkills URL & Reference-Chain Analysis -- glue package.

Holds the parts of the pipeline that are not covered by the self-contained
replication module in ``replication/`` (package ``gitskills_replication``):

    config      -- paths to data (data/raw, data/derived, results), shared by notebooks and scripts
    benchmarks  -- list of benchmark repositories (research corpora of malicious skills)
    feeds       -- external reputation sources for level 5: Google Safe Browsing, filtering DNS resolvers

The trust-ring classification (stage 2) and the level-5 review (stage 5) live in
``notebooks/``; the corpus, URL index and role classification (stages 1 and 4) in
``replication/``; the browser-vs-agent study (stage 6) in ``crawler/``.
"""

__version__ = "0.2.0"
