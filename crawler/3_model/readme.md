# 3_model: LLM classification of response differences

Purpose: classify each browser-vs-agent URL pair flagged by stage 2 into a difference category (e.g. ACCESS_RESTRICTION, BOT_DETECTION, FORMAT_DIFFERENCE, UNCERTAIN) with a security-relevance rating, using an LLM with a strict JSON schema.

Input: `comparison_results/high_differences.csv` (output of `2_rapidfuzz/compare_responses_rapidfuzz.py`), placed next to the script.

Command:

    pip install requests
    export LLM_API_URL=http://localhost:5001/v1/chat/completions   # default
    export LLM_MODEL=local                                          # default
    python classify_responses.py

Output: `classified_results.jsonl` (one JSON object per URL, appended; already-classified URLs are skipped on re-run).

Dependencies: `requests` and an OpenAI-compatible chat-completions endpoint that supports `response_format` with `json_schema`. The original run used a locally hosted model (the team report names Qwen 3.5 9B); the exact model is not recorded in code, so set `LLM_API_URL` / `LLM_MODEL` to reproduce.
