
import json
from urllib.parse import urlparse

import numpy as np
import pandas as pd

from sentence_transformers import SentenceTransformer
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import normalize


records = []

with open("classified_results.jsonl", "r", encoding="utf-8") as f:
    for line in f:
        if line.strip():
            records.append(json.loads(line))

df = pd.DataFrame(records)

df["domain"] = df["url"].apply(
    lambda u: urlparse(u).netloc if pd.notna(u) else ""
)


if "error" in df.columns:
    no_errors = df["error"].isna()
else:
    no_errors = pd.Series(True, index=df.index)

df_clean = df[
    no_errors
    & (df["content_is_substantially_different"] == True)
].copy()

print(
    f"All records: {len(df)} | "
    f"After filtering: {len(df_clean)}"
)

if len(df_clean) < 11:
    raise ValueError("Too few records to test k from 2 to 10.")


df_clean["text_for_clustering"] = (
    "Browser: "
    + df_clean["browser_summary"].fillna("")
    + " | Agent: "
    + df_clean["agent_summary"].fillna("")
    + " | Reason: "
    + df_clean["explanation"].fillna("")
)

texts = df_clean["text_for_clustering"].tolist()



print("\nGenerating embeddings...")

model = SentenceTransformer("all-MiniLM-L6-v2")

embeddings = model.encode(
    texts,
    show_progress_bar=True
)

embeddings_norm = normalize(embeddings)


K_RANGE = range(2, 11)

silhouette_results = {}

print("\n--- Silhouette Score ---")

for k in K_RANGE:
    km_test = KMeans(
        n_clusters=k,
        random_state=42,
        n_init=20
    )

    labels_test = km_test.fit_predict(embeddings_norm)

    score = silhouette_score(
        embeddings_norm,
        labels_test,
        metric="cosine"
    )

    silhouette_results[k] = score

    print(f"k = {k}: Silhouette Score = {score:.4f}")


BEST_K = max(
    silhouette_results,
    key=silhouette_results.get
)

BEST_SCORE = silhouette_results[BEST_K]

print("\n--- Best configuration ---")
print(f"Selected k: {BEST_K}")
print(f"Silhouette Score: {BEST_SCORE:.4f}")


kmeans = KMeans(
    n_clusters=BEST_K,
    random_state=42,
    n_init=20
)

df_clean["cluster"] = kmeans.fit_predict(embeddings_norm)



tfidf = TfidfVectorizer(
    stop_words="english",
    max_features=1000,
    ngram_range=(1, 2)
)

tfidf_matrix = tfidf.fit_transform(texts)

feature_names = np.array(
    tfidf.get_feature_names_out()
)


print(f"\n--- Clustering results (k={BEST_K}) ---")

for cluster_id in range(BEST_K):

    cluster_mask = (
        df_clean["cluster"] == cluster_id
    ).values

    cluster_df = df_clean[cluster_mask]

    cluster_embeddings = embeddings_norm[cluster_mask]

    centroid = kmeans.cluster_centers_[cluster_id].reshape(1, -1)

    mean_tfidf = np.asarray(
        tfidf_matrix[cluster_mask].mean(axis=0)
    ).ravel()

    top_terms = feature_names[
        mean_tfidf.argsort()[::-1][:6]
    ]

    distances = np.linalg.norm(
        cluster_embeddings - centroid,
        axis=1
    )

    closest_indices = np.argsort(distances)[:3]

    print(
        f"\n[cluster {cluster_id}] "
        f"URLs: {len(cluster_df)} "
        f"({len(cluster_df) / len(df_clean) * 100:.1f}%) "
        f"| Unique domains: {cluster_df['domain'].nunique()}"
    )

    print(f"Top terms: {', '.join(top_terms)}")
    print("3 closest to the centroid:")

    for rank, idx in enumerate(closest_indices, 1):

        row = cluster_df.iloc[idx]

        print(f"\n{rank}. {row['url']} (dist: {distances[idx]:.3f})")
        print(f"   Browser: {row['browser_summary']}")
        print(f"   Agent:   {row['agent_summary']}")



df_clean.to_json(
    "clustered_results.jsonl",
    orient="records",
    lines=True,
    force_ascii=False
)

print("\nResults saved to clustered_results.jsonl")
