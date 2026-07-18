import os
import datetime
import chromadb
import numpy as np
from sklearn.cluster import KMeans
from collections import defaultdict
import json

CHROMA_PATH = "E:/hermes/discovery_engine/chroma_db"
REPORT_PATH = "E:/hermes/discovery_engine/03_theme_report.md"

def extract_themes_offline(embeddings, documents, n_clusters=10):
    """
    Groups reviews into clusters using K-Means and returns the top examples per cluster.
    This avoids sending 50,000 reviews to an LLM. We only send the clusters later.
    """
    print(f"Clustering {len(embeddings)} documents into {n_clusters} themes...")
    
    # Convert to numpy array for scikit-learn
    X = np.array(embeddings)
    
    # Run K-Means
    kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init="auto")
    kmeans.fit(X)
    
    # Calculate distance to cluster centers to find the most representative reviews
    clusters = defaultdict(list)
    for i, label in enumerate(kmeans.labels_):
        distance = np.linalg.norm(X[i] - kmeans.cluster_centers_[label])
        clusters[label].append({
            "text": documents[i],
            "distance": distance
        })
        
    # Sort by distance (closest to center = most representative)
    for label in clusters:
        clusters[label] = sorted(clusters[label], key=lambda x: x["distance"])
        
    return clusters

def generate_theme_report(clusters, total_docs):
    report = f"""## 🎯 Theme Discovery Report — Phase 3
─────────────────────────────────────────
**Date:** {datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
**Methodology:** Unsupervised K-Means Clustering on Nemotron Embeddings
**Documents Analyzed:** {total_docs}

### Discovered Clusters (Auto-Grouped):
*Note: In production, these clusters are fed to an LLM (like Gemini or DS2API) to auto-generate the names. Below are the most representative quotes per cluster.*

"""
    # Sort clusters by size (descending)
    sorted_labels = sorted(clusters.keys(), key=lambda k: len(clusters[k]), reverse=True)
    
    for label in sorted_labels:
        cluster_docs = clusters[label]
        percentage = (len(cluster_docs) / total_docs) * 100
        
        report += f"#### Cluster {label} (Size: {len(cluster_docs)} reviews | {percentage:.1f}%)\n"
        report += "**Top Representative Quotes:**\n"
        # Print top 3 closest to center
        for doc in cluster_docs[:3]:
            # Clean up the text for markdown
            clean_text = doc['text'].replace('\n', ' ').strip()
            if len(clean_text) > 120:
                clean_text = clean_text[:117] + "..."
            report += f"- *\"{clean_text}\"*\n"
        report += "\n"
        
    return report

def main():
    print("Loading vectors from ChromaDB...")
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    collection = client.get_collection("user_feedback")
    
    # Get all documents and embeddings
    # In production with millions of rows, we would sample or paginate this
    data = collection.get(include=['embeddings', 'documents'])
    
    embeddings = data.get('embeddings', [])
    documents = data.get('documents', [])
    
    if embeddings is None or len(embeddings) == 0:
        print("No embeddings found in ChromaDB. Run Phase 2 first.")
        return
        
    clusters = extract_themes_offline(embeddings, documents, n_clusters=8)
    
    report_content = generate_theme_report(clusters, len(documents))
    
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(report_content)
        
    print(f"Phase 3 Complete! Themes extracted and written to {REPORT_PATH}")

if __name__ == "__main__":
    main()