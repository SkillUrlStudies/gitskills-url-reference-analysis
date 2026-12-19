"""Stage 3: external reputation sources (feeds) for level 5.

- ``gsb_lookup`` -- Google Safe Browsing Lookup API v4 (URLs of levels 1-5) -> table ``url_verdicts``.
- ``dns_check``  -- filtering resolvers Cloudflare 1.1.1.2 and Quad9 9.9.9.9 (hosts of levels 2-5) -> ``host_dns``.
- hagezi TIF (annotation only, never promotes): the logic lives in the extension cells of
  ``notebooks/02_trust_rings.ipynb``; the feed file is in ``data/raw/feeds/``.

Level 5 is reached only through an exact-URL hit in Google Safe Browsing or PhishTank/OpenPhish,
or a host blocked by both filtering resolvers while the control resolvers answer.

Both scripts are resumable and need network access; their time-dependent results
(measurement date) are part of the study's output.
"""
