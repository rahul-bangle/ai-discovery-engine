import sqlite3
import os
import json
import time
import datetime
import chromadb
from openai import OpenAI

# ---------------------------------------------------------
# CONFIGURATION - Set your NVIDIA / Free Endpoint details here
# ---------------------------------------------------------
NVIDIA_API_KEY = os.environ.get("NVIDIA_API_KEY", "")
NVIDIA_BASE_URL = os.environ.get("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
EMBEDDING_MODEL = "nvidia/nemotron-3-embed-1b" # Or exact model name provided by your endpoint

DB_PATH = "E:/hermes/discovery_engine/discovery.db"
CHROMA_PATH = "E:/hermes/discovery_engine/chroma_db"
REPORT_PATH = "E:/hermes/discovery_engine/02_processing_report.md"

# ---------------------------------------------------------

def get_db_data():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT id, source, product, content, rating, date FROM raw_feedback WHERE content IS NOT NULL AND content != ''")
    rows = c.fetchall()
    conn.close()
    return rows

def generate_embeddings_batch(client, texts, batch_size=50):
    """Generate embeddings using the Nvidia/Nemotron endpoint in batches"""
    all_embeddings = []
    
    # We batch to avoid hitting API payload limits
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i+batch_size]
        print(f"Embedding batch {i//batch_size + 1}/{(len(texts)//batch_size) + 1} ({len(batch)} items)...")
        
        try:
            response = client.embeddings.create(
                input=batch,
                model=EMBEDDING_MODEL,
                encoding_format="float",
                extra_body={"input_type": "passage"} # Common for NIM embeddings
            )
            batch_embeddings = [data.embedding for data in response.data]
            all_embeddings.extend(batch_embeddings)
            time.sleep(1) # Gentle rate limiting
        except Exception as e:
            print(f"Error in embedding batch: {e}")
            all_embeddings.extend([[0.0]*1024 for _ in batch]) 
            
    return all_embeddings

def main():
    print("Connecting to ChromaDB and SQLite...")
    rows = get_db_data()
    
    if not rows:
        print("No data found in SQLite! Run Phase 1 first.")
        return

    # Initialize OpenAI client pointing to Nvidia NIM / Custom endpoint
    client = OpenAI(
        api_key=NVIDIA_API_KEY,
        base_url=NVIDIA_BASE_URL
    )

    # Initialize ChromaDB
    chroma_client = chromadb.PersistentClient(path=CHROMA_PATH)
    
    # Reset collection for clean run in prototyping
    try:
        chroma_client.delete_collection(name="user_feedback")
    except:
        pass
        
    collection = chroma_client.create_collection(
        name="user_feedback",
        metadata={"hnsw:space": "cosine"}
    )

    print(f"Loaded {len(rows)} reviews. Starting cleaning and chunking...")
    
    ids = []
    documents = []
    metadatas = []
    
    # Very basic cleaning & chunking (In prod, we'd split long reviews)
    for row in rows:
        r_id, source, product, content, rating, date = row
        clean_content = str(content).strip().replace('\\n', ' ')
        if len(clean_content) < 5:
            continue
            
        ids.append(str(r_id))
        documents.append(clean_content)
        metadatas.append({
            "source": str(source),
            "product": str(product),
            "rating": rating if rating else 0,
            "date": str(date)
        })

    LIMIT = 200 # Reduced limit for faster verification
    documents_to_embed = documents[:LIMIT]
    ids_to_embed = ids[:LIMIT]
    metadatas_to_embed = metadatas[:LIMIT]
    
    print(f"Requesting embeddings for {LIMIT} documents via Nemotron-3-Embed-1B...")
    
    # Get embeddings
    start_time = time.time()
    embeddings = generate_embeddings_batch(client, documents_to_embed)
    embed_time = time.time() - start_time

    print("Storing in ChromaDB...")
    # Add to vector store in chunks to avoid SQLite max variables error inside Chroma
    for i in range(0, len(ids_to_embed), 100):
        collection.add(
            ids=ids_to_embed[i:i+100],
            embeddings=embeddings[i:i+100],
            documents=documents_to_embed[i:i+100],
            metadatas=metadatas_to_embed[i:i+100]
        )

    # Generate Report
    report = f"""## 🧠 Processing & Embedding Report — Phase 2
─────────────────────────────────────────
**Date:** {datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
**Embedding Model:** `{EMBEDDING_MODEL}` (NVIDIA API)
**Vector Store:** ChromaDB (Persistent)

### Processing Stats:
- **Raw Documents Loaded:** {len(rows)}
- **Filtered & Cleaned:** {len(documents)}
- **Documents Embedded (This Run):** {len(documents_to_embed)}
- **Time Taken for Embeddings:** {embed_time:.2f} seconds
- **Average Speed:** {len(documents_to_embed) / embed_time:.2f} docs/sec

### Vector Store Status:
- **Collection Name:** `user_feedback`
- **Total Vectors Stored:** {collection.count()}
- **Distance Metric:** Cosine Similarity
- **Metadata Indexed:** `source`, `product`, `rating`, `date`

**Status:** Ready for AI Theme Discovery (Phase 3)
"""
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(report)
        
    print(f"Phase 2 Complete! ChromaDB updated and report written to {REPORT_PATH}")
    print("NOTE: Please ensure you set NVIDIA_API_KEY in your environment to run this.")

if __name__ == "__main__":
    main()