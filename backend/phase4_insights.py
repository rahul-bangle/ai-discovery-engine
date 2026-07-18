import chromadb
import os
import datetime
from groq import Groq

# Keys and config
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
NVIDIA_API_KEY = os.environ.get("NVIDIA_API_KEY", "")
NVIDIA_BASE_URL = os.environ.get("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
EMBEDDING_MODEL = "nvidia/nemotron-3-embed-1b"

CHROMA_PATH = "E:/hermes/discovery_engine/chroma_db"
REPORT_PATH = "E:/hermes/discovery_engine/04_insights_report.md"

def get_embedding(text):
    from openai import OpenAI
    client = OpenAI(api_key=NVIDIA_API_KEY, base_url=NVIDIA_BASE_URL)
    response = client.embeddings.create(
        input=[text],
        model=EMBEDDING_MODEL,
        encoding_format="float",
        extra_body={"input_type": "query"}
    )
    return response.data[0].embedding

def query_discovery_engine(question, top_k=15):
    print(f"\\n🔍 Searching context for: '{question}'...")
    
    # 1. Embed the user's question
    query_embedding = get_embedding(question)
    
    # 2. Search ChromaDB for relevant reviews
    client = chromadb.PersistentClient(path=CHROMA_PATH)
    collection = client.get_collection("user_feedback")
    
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k
    )
    
    documents = results['documents'][0]
    metadatas = results['metadatas'][0]
    
    # 3. Format the context for the LLM
    context = ""
    for i, doc in enumerate(documents):
        app = metadatas[i].get('product', 'Unknown App')
        rating = metadatas[i].get('rating', 'N/A')
        context += f"[{app} - {rating} Stars] User Review: {doc}\\n\\n"
        
    print(f"Found {len(documents)} highly relevant reviews. Sending to Groq (Llama-3-70B) for synthesis...")
    
    # 4. Ask Groq (Llama-3-70B) to synthesize the answer
    groq_client = Groq(api_key=GROQ_API_KEY)
    
    prompt = f"""You are a Senior Product Manager analyzing user feedback for quick-commerce apps (Blinkit, Zepto).
    
I will provide you with raw user reviews retrieved from our database that are relevant to a specific question.
Your job is to synthesize these reviews and answer the question with a structured, data-driven PM insight report.

Rules:
1. Be concise, sharp, and structured. Use bullet points.
2. ALWAYS back up your claims with exact short quotes from the provided context.
3. If the context doesn't contain enough info to answer, say so. Do not invent data.
4. Categorize findings into 'High Confidence' (multiple mentions) or 'Low Confidence' (one or two mentions).

USER QUESTION: {question}

RETRIEVED CONTEXT (Real User Reviews):
{context}

Generate the PM Insight Report:
"""

    chat_completion = groq_client.chat.completions.create(
        messages=[
            {"role": "system", "content": "You are a sharp, data-driven Senior PM."},
            {"role": "user", "content": prompt}
        ],
        model="llama-3.3-70b-versatile",

        temperature=0.2, # Low temp for analytical consistency
    )
    
    return chat_completion.choices[0].message.content

def main():
    questions = [
        "What frustrations emerge repeatedly regarding delivery?",
        "Are there any specific complaints about pricing, fees, or hidden charges?"
    ]
    
    full_report = f"""## 🧠 AI Insight Generation Report — Phase 4
─────────────────────────────────────────
**Date:** {datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
**LLM Used:** Groq (Llama-3-70B-8192)
**Retrieval Engine:** ChromaDB + Nemotron Embeddings

"""
    
    for q in questions:
        answer = query_discovery_engine(q)
        full_report += f"### ❓ Question: {q}\\n\\n"
        full_report += f"{answer}\\n\\n---\\n\\n"
        
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write(full_report)
        
    print(f"\\n✅ Phase 4 Complete! Insights successfully generated and written to {REPORT_PATH}")

if __name__ == "__main__":
    main()