import os
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import chromadb
from groq import Groq
import json

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Keys and config - LOADED FROM ENVIRONMENT VARIABLES (NEVER HARDCODE IN PROD)
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
NVIDIA_API_KEY = os.environ.get("NVIDIA_API_KEY", "")
NVIDIA_BASE_URL = os.environ.get("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
EMBEDDING_MODEL = "nvidia/nemotron-3-embed-1b"
CHROMA_PATH = "./chroma_db"

if not GROQ_API_KEY or not NVIDIA_API_KEY:
    print("WARNING: API Keys not found in environment. Please check your .env file.")

class SearchRequest(BaseModel):
    query: str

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

@app.post("/api/search")
async def search_insights(req: SearchRequest):
    try:
        # 1. Embed Query
        query_embedding = get_embedding(req.query)
        
        # 2. Search Chroma
        client = chromadb.PersistentClient(path=CHROMA_PATH)
        collection = client.get_collection("user_feedback")
        
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=15
        )
        
        documents = results['documents'][0]
        metadatas = results['metadatas'][0]
        
        # Format for LLM
        context = ""
        evidence_list = []
        for i, doc in enumerate(documents):
            app_name = metadatas[i].get('product', 'Unknown')
            rating = metadatas[i].get('rating', 'N/A')
            date = metadatas[i].get('date', 'Unknown Date')
            
            context += f"[{app_name} - {rating} Stars] User Review: {doc}\\n"
            
            # Save for UI Evidence Panel
            evidence_list.append({
                "id": f"rev_{i}",
                "app": app_name,
                "rating": rating,
                "date": date[:10],
                "text": doc
            })
            
        # 3. Ask Groq
        groq_client = Groq(api_key=GROQ_API_KEY)
        
        prompt = f"""You are a Senior Product Manager analyzing user feedback.
Analyze these reviews to answer: "{req.query}"

Provide your response strictly in the following JSON format. Do not include markdown formatting like ```json.
{{
    "summary_text": "A 1-2 sentence high-level summary of the findings.",
    "findings": [
        {{
            "title": "Finding title (e.g. 'Delivery Delays')",
            "confidence": "High" or "Low",
            "description": "Short explanation of the finding based on the reviews."
        }}
    ]
}}

RETRIEVED CONTEXT:
{context}
"""

        completion = groq_client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model="llama-3.3-70b-versatile",
            temperature=0.1,
            response_format={"type": "json_object"}
        )
        
        insight_data = json.loads(completion.choices[0].message.content)
        
        return {
            "insight": insight_data,
            "evidence": evidence_list,
            "stats": {
                "reviews_analyzed": len(documents),
                "model_used": "Llama-3.3-70B"
            }
        }
        
    except Exception as e:
        print(f"Error: {e}")
        raise HTTPException(status_code=500, detail=str(e))

# Serve the HTML frontend
@app.get("/")
async def serve_ui():
    return FileResponse("../frontend/index.html")

# Serve static files if needed
app.mount("/static", StaticFiles(directory="../frontend"), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)