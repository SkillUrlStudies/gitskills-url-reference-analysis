# 4_clustering: grouping classified differences

Purpose: cluster the LLM-classified URL pairs from stage 3 by the semantics of their browser/agent summaries and explanation, then print per-cluster size, unique domains, top TF-IDF terms and the three URLs closest to each centroid.

Input: `classified_results.jsonl` (output of `3_model/classify_responses.py`), placed next to the script. Only records without an `error` field and with `content_is_substantially_different == true` are clustered; at least 11 such records are required.

Command:

    pip install sentence-transformers scikit-learn pandas numpy
    python cluster_results.py

Output: `clustered_results.jsonl` (the filtered records with an added `domain`, `text_for_clustering` and `cluster` column).

Method: sentence embeddings from `all-MiniLM-L6-v2` (sentence-transformers), L2-normalised; K-means (`random_state=42`, `n_init=20`) for k = 2..10, with k chosen by the best cosine silhouette score.

Dependencies: sentence-transformers, scikit-learn, pandas, numpy. The embedding model is downloaded on first run.
