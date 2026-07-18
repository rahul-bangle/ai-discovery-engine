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

# Serve the HTML frontend directly from a Python string to avoid ALL path issues on Render/Railway
from fastapi.responses import HTMLResponse

html_content = """
<!DOCTYPE html>
<html class="dark" lang="en"><head>
<meta charset="utf-8"/>
<meta content="width=device-width, initial-scale=1.0" name="viewport"/>
<title>Discovery Engine V1</title>
<script src="https://cdn.tailwindcss.com?plugins=forms,container-queries"></script>
<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&amp;display=swap" rel="stylesheet"/>
<link href="https://fonts.googleapis.com" rel="preconnect"/>
<link crossorigin="" href="https://fonts.gstatic.com" rel="preconnect"/>
<link href="https://fonts.googleapis.com/css2?family=Geist:wght@100..900&amp;family=Inter:wght@100..900&amp;family=JetBrains+Mono:ital,wght@0,100..800;1,100..800&amp;display=swap" rel="stylesheet"/>
<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&amp;display=swap" rel="stylesheet"/>
<script id="tailwind-config">
        tailwind.config = {
          darkMode: "class",
          theme: {
            extend: {
              "colors": {
                      "background": "#131315",
                      "inverse-surface": "#e5e1e4",
                      "primary-fixed": "#d8e2ff",
                      "on-background": "#e5e1e4",
                      "error-container": "#93000a",
                      "surface-tint": "#adc6ff",
                      "surface": "#131315",
                      "on-error-container": "#ffdad6",
                      "on-error": "#690005",
                      "surface-bright": "#39393b",
                      "primary-fixed-dim": "#adc6ff",
                      "on-primary-fixed": "#001a42",
                      "primary": "#adc6ff",
                      "on-primary": "#002e6a",
                      "on-tertiary-fixed": "#1b1b1e",
                      "on-secondary": "#490080",
                      "on-surface-variant": "#c2c6d6",
                      "outline": "#8c909f",
                      "outline-variant": "#424754",
                      "on-secondary-container": "#d6a9ff",
                      "primary-container": "#4d8eff",
                      "secondary-fixed": "#f0dbff",
                      "secondary": "#ddb7ff",
                      "on-surface": "#e5e1e4",
                      "secondary-container": "#6f00be",
                      "surface-variant": "#353437",
                      "on-tertiary": "#303033",
                      "surface-container": "#201f22",
                      "inverse-on-surface": "#313032",
                      "tertiary": "#c8c6c9",
                      "surface-container-highest": "#353437",
                      "secondary-fixed-dim": "#ddb7ff",
                      "surface-container-high": "#2a2a2c",
                      "tertiary-fixed-dim": "#c8c6c9",
                      "tertiary-container": "#919094",
                      "on-tertiary-container": "#29292c",
                      "error": "#ffb4ab",
                      "on-primary-container": "#00285d",
                      "tertiary-fixed": "#e4e1e5",
                      "surface-container-low": "#1c1b1d",
                      "inverse-primary": "#005ac2",
                      "surface-container-lowest": "#0e0e10",
                      "on-secondary-fixed-variant": "#6900b3",
                      "on-primary-fixed-variant": "#004395",
                      "surface-dim": "#131315",
                      "on-secondary-fixed": "#2c0051",
                      "on-tertiary-fixed-variant": "#47464a"
              },
              "borderRadius": {
                      "DEFAULT": "0.125rem",
                      "lg": "0.25rem",
                      "xl": "0.5rem",
                      "full": "0.75rem"
              },
              "spacing": {
                      "sidebar_width": "240px",
                      "stack_gap_sm": "0.5rem",
                      "container_padding": "1.5rem",
                      "gutter": "1rem",
                      "stack_gap_md": "1rem",
                      "evidence_panel_width": "360px"
              },
              "fontFamily": {
                      "headline-lg": [
                              "Inter"
                      ],
                      "headline-md": [
                              "Inter"
                      ],
                      "mono-data": [
                              "JetBrains Mono"
                      ],
                      "body-base": [
                              "Inter"
                      ],
                      "body-sm": [
                              "Inter"
                      ],
                      "label-caps": [
                              "Geist"
                      ],
                      "mono-label": [
                              "JetBrains Mono"
                      ]
              },
              "fontSize": {
                      "headline-lg": [
                              "32px",
                              {
                                      "lineHeight": "40px",
                                      "letterSpacing": "-0.02em",
                                      "fontWeight": "600"
                              }
                      ],
                      "headline-md": [
                              "24px",
                              {
                                      "lineHeight": "32px",
                                      "letterSpacing": "-0.01em",
                                      "fontWeight": "600"
                              }
                      ],
                      "mono-data": [
                              "13px",
                              {
                                      "lineHeight": "18px",
                                      "fontWeight": "400"
                              }
                      ],
                      "body-base": [
                              "14px",
                              {
                                      "lineHeight": "20px",
                                      "fontWeight": "400"
                              }
                      ],
                      "body-sm": [
                              "12px",
                              {
                                      "lineHeight": "16px",
                                      "fontWeight": "400"
                              }
                      ],
                      "label-caps": [
                              "11px",
                              {
                                      "lineHeight": "12px",
                                      "letterSpacing": "0.05em",
                                      "fontWeight": "600"
                              }
                      ],
                      "mono-label": [
                              "11px",
                              {
                                      "lineHeight": "14px",
                                      "fontWeight": "500"
                              }
                      ]
              }
      },
          },
        }
      </script>
<style>
        body {
            background-color: #09090b; /* Base Level 0 per spec */
            color: #e5e1e4;
        }
        .surface-level-1 {
            background-color: #18181b; /* Surface Level 1 per spec */
            border: 1px solid #27272a;
        }
        .receipt-card {
            background-color: #121214; /* Slightly darker than surface */
            border: 1px solid #27272a;
        }
        .receipt-divider {
            border-top: 1px dashed #27272a;
        }
        .input-ring:focus-within {
            box-shadow: 0 0 0 1px #3b82f6; /* Electric Blue ring */
        }
        
        /* Custom scrollbar for dark theme */
        ::-webkit-scrollbar {
            width: 8px;
            height: 8px;
        }
        ::-webkit-scrollbar-track {
            background: #09090b;
        }
        ::-webkit-scrollbar-thumb {
            background: #27272a;
            border-radius: 4px;
        }
        ::-webkit-scrollbar-thumb:hover {
            background: #424754;
        }
    </style>
</head>
<body class="font-body-base text-body-base antialiased h-screen w-screen overflow-hidden flex selection:bg-primary-container selection:text-white">
<!-- Left Sidebar (240px) - SideNavBar -->
<nav class="w-[240px] h-screen fixed left-0 top-0 bg-surface dark:bg-surface border-r border-outline-variant flex flex-col p-4 gap-y-4 z-50">
<!-- Header -->
<div class="flex items-center gap-3 px-2 py-4 mb-2">
<div class="w-8 h-8 rounded bg-primary-container flex items-center justify-center shrink-0">
<span class="material-symbols-outlined text-white text-lg" style="font-variation-settings: 'FILL' 1;">hub</span>
</div>
<div class="flex flex-col">
<span class="font-headline-md text-[16px] leading-tight font-bold text-on-surface">Discovery Engine V1</span>
<span class="font-mono-label text-on-surface-variant text-[10px]">AI Analytics Hub</span>
</div>
</div>
<!-- Navigation Tabs -->
<div class="flex flex-col gap-1 flex-1 overflow-y-auto">
<div class="px-2 py-1 mb-1">
<span class="font-label-caps text-on-surface-variant">WORKSPACE</span>
</div>
<a class="flex items-center gap-3 px-3 py-2 rounded-DEFAULT text-primary font-bold bg-primary-container/10 active:scale-95 duration-150 cursor-default" href="#">
<span class="material-symbols-outlined text-[18px]">database</span>
<span>Data Sources</span>
</a>
<a class="flex items-center gap-3 px-3 py-2 rounded-DEFAULT text-on-surface-variant font-medium opacity-50 cursor-not-allowed" href="#" title="Coming soon">
<span class="material-symbols-outlined text-[18px]">hub</span>
<span>Theme Explorer <span class="text-[9px] bg-[#27272a] px-1 rounded ml-1">WIP</span></span>
</a>
<a class="flex items-center gap-3 px-3 py-2 rounded-DEFAULT text-on-surface-variant font-medium opacity-50 cursor-not-allowed" href="#" title="Coming soon">
<span class="material-symbols-outlined text-[18px]">psychology</span>
<span>Model Config <span class="text-[9px] bg-[#27272a] px-1 rounded ml-1">WIP</span></span>
</a>
<a class="flex items-center gap-3 px-3 py-2 rounded-DEFAULT text-on-surface-variant font-medium opacity-50 cursor-not-allowed" href="#" title="Coming soon">
<span class="material-symbols-outlined text-[18px]">history</span>
<span>History <span class="text-[9px] bg-[#27272a] px-1 rounded ml-1">WIP</span></span>
</a>
</div>
<!-- Data Sources Module (Custom injected content based on prompt) -->
<div class="mt-4 border-t border-outline-variant pt-4 pb-2">
<div class="px-2 py-1 mb-2">
<span class="font-label-caps text-on-surface-variant">DATA PIPELINE STATUS</span>
</div>
<div class="flex flex-col gap-2 px-2">
<div class="flex items-start gap-2">
<div class="w-1.5 h-1.5 rounded-full bg-green-500 mt-1.5 shrink-0 shadow-[0_0_8px_rgba(34,197,94,0.4)]"></div>
<div class="flex flex-col">
<span class="font-mono-data text-[11px] text-on-surface">Play Store (Blinkit)</span>
<span class="font-mono-data text-[10px] text-on-surface-variant">1,245 reviews (Synced)</span>
</div>
</div>
<div class="flex items-start gap-2">
<div class="w-1.5 h-1.5 rounded-full bg-green-500 mt-1.5 shrink-0 shadow-[0_0_8px_rgba(34,197,94,0.4)]"></div>
<div class="flex flex-col">
<span class="font-mono-data text-[11px] text-on-surface">Play Store (Zepto)</span>
<span class="font-mono-data text-[10px] text-on-surface-variant">980 reviews (Synced)</span>
</div>
</div>
<div class="flex items-start gap-2 mt-2">
<div class="w-1.5 h-1.5 rounded-full bg-[#a855f7] mt-1.5 shrink-0 shadow-[0_0_8px_rgba(168,85,247,0.4)]"></div>
<div class="flex flex-col">
<span class="font-mono-data text-[11px] text-on-surface">Vector DB Status</span>
<span class="font-mono-data text-[10px] text-on-surface-variant">2,225 chunks embedded</span>
<span class="font-mono-data text-[10px] text-primary mt-0.5">Nemotron-1B</span>
</div>
</div>
</div>
</div>
</nav>
<!-- Top App Bar -->
<header class="h-16 fixed top-0 right-0 left-[240px] z-40 bg-background dark:bg-background border-b border-outline-variant flex items-center justify-between px-6">
<!-- Search -->
<div class="flex-1 max-w-2xl bg-[#09090b] border border-[#27272a] rounded-DEFAULT flex items-center px-3 py-2 input-ring transition-shadow h-10 group relative">
<span class="material-symbols-outlined text-outline mr-2 text-[20px] group-focus-within:text-primary transition-colors">search</span>
<input id="search-input" class="bg-transparent border-none outline-none w-full text-on-surface font-body-base placeholder:text-outline-variant h-full p-0 focus:ring-0" placeholder="Ask anything about user feedback..." type="text" value=""/>
<div class="absolute right-2 top-1/2 -translate-y-1/2 flex items-center gap-1">
<kbd class="font-mono-label text-[10px] text-outline-variant bg-surface-container px-1.5 py-0.5 rounded">⌘</kbd>
<kbd class="font-mono-label text-[10px] text-outline-variant bg-surface-container px-1.5 py-0.5 rounded">K</kbd>
</div>
</div>
<!-- Trailing Actions -->
<div class="flex items-center gap-2 ml-4">
<button class="w-9 h-9 rounded-DEFAULT flex items-center justify-center text-on-surface-variant hover:text-on-surface hover:bg-surface-container transition-all">
<span class="material-symbols-outlined text-[20px]">notifications</span>
</button>
<button class="w-9 h-9 rounded-DEFAULT flex items-center justify-center text-on-surface-variant hover:text-on-surface hover:bg-surface-container transition-all">
<span class="material-symbols-outlined text-[20px]">help_outline</span>
</button>
<div class="w-px h-5 bg-outline-variant mx-1"></div>
<button class="flex items-center gap-2 pl-2 pr-1 py-1 rounded-DEFAULT hover:bg-surface-container transition-colors">
<div class="w-7 h-7 rounded-full bg-surface-variant border border-outline-variant overflow-hidden">
<img class="w-full h-full object-cover" data-alt="A macro shot of a sleek, minimalist metallic sphere reflecting neon purple and blue light in a dark void. Highly detailed, 8k resolution, futuristic aesthetic." src="https://lh3.googleusercontent.com/aida-public/AB6AXuB2W4pGes0p-RoXR_GWjTgFfoEEOmCWXA9d-a02IT51lyeSJ3d3oXzjuOe0IZfIE6W8aeCg5WGGcQbeJTHi2pD9tCZzas0op8tTHiBKi1iAvquntfvmncP5_-61IiRx2rc-FoHC_c8qLbzlrxrAqrqqk4u7d6biko5oBw7x6m3Os0jZ2szGv-myHJ4d0NgFVilC6tOWnoctcKDzncHcAAj8JLBGv-BVdYQrhcUmTCYhFyhOTIgbW7ZA8uJZY_FHxXGJc8cEqFmxBzs"/>
</div>
<span class="material-symbols-outlined text-[16px] text-on-surface-variant">expand_more</span>
</button>
</div>
</header>
<!-- Main Content Area (Layout Grid) -->
<main class="ml-[240px] pt-16 flex-1 flex h-screen overflow-hidden">
<!-- Center Column (Insight Engine - Fluid) -->
<div class="flex-1 overflow-y-auto p-6 bg-[#09090b] flex flex-col gap-6 relative">
    <div class="flex flex-col gap-2 max-w-4xl mx-auto w-full">
        
        <div id="loading-state" class="hidden flex flex-col items-center justify-center py-20">
            <span class="material-symbols-outlined text-primary text-4xl animate-spin mb-4">progress_activity</span>
            <p class="font-mono-data text-on-surface-variant">Querying Vector DB & Generating Insights...</p>
        </div>

        <div id="insight-container">
            <div class="flex items-center gap-3 mb-2">
                <div class="w-8 h-8 rounded-DEFAULT bg-[#a855f7]/10 border border-[#a855f7]/30 flex items-center justify-center">
                    <span class="material-symbols-outlined text-[#a855f7] text-[18px]">auto_awesome</span>
                </div>
                <h1 class="font-headline-md text-on-surface">Generated Insight</h1>
            </div>
            
            <!-- Insight Report Card -->
            <div class="surface-level-1 rounded-lg p-6 relative overflow-hidden group">
                <p id="insight-summary" class="font-body-base text-on-surface-variant mb-6 leading-relaxed">
                    Type a question in the search bar above to generate an insight report based on real user reviews.
                </p>
                <div id="findings-list" class="flex flex-col gap-3">
                    <!-- Dynamic findings will go here -->
                </div>
            </div>

            <!-- Metadata Badge -->
            <div id="meta-badge" class="hidden mt-6 inline-flex items-center gap-2 font-mono-data text-[11px] text-outline-variant bg-[#09090b] border border-[#27272a] rounded px-3 py-1.5">
                <span class="material-symbols-outlined text-[14px] text-[#a855f7]">memory</span>
                <span id="meta-text">Analyzed X reviews using Y</span>
            </div>
        </div>

        <!-- Theme Explorer Clusters -->
        <div class="mt-4 flex flex-col gap-3">
            <span class="font-label-caps text-on-surface-variant px-1">THEME CLUSTERS IN CONTEXT</span>
            <div class="flex flex-wrap gap-2">
                <button class="bg-[#18181b] border border-primary/30 text-primary font-mono-label px-3 py-1.5 rounded flex items-center gap-2 hover:bg-primary/10 transition-colors" onclick="document.getElementById('search-input').value='Delivery Delays'; triggerSearch();">
                    <span>🚚</span><span>Delivery Delays</span><span class="text-primary/50">(17%)</span>
                </button>
                <button class="bg-[#18181b] border border-[#27272a] text-on-surface font-mono-label px-3 py-1.5 rounded flex items-center gap-2 hover:border-outline-variant transition-colors" onclick="document.getElementById('search-input').value='Pricing and Hidden Fees'; triggerSearch();">
                    <span>💸</span><span>Hidden Fees</span><span class="text-outline-variant">(9%)</span>
                </button>
            </div>
        </div>
    </div>
</div>

<!-- Right Evidence Panel (360px) -->
<aside class="w-[360px] border-l border-outline-variant bg-surface-level-1 h-full flex flex-col z-10 shadow-[-4px_0_24px_rgba(0,0,0,0.5)]">
    <div class="p-4 border-b border-outline-variant flex items-center justify-between sticky top-0 bg-[#18181b]/90 backdrop-blur z-20">
        <h2 class="font-headline-md text-[18px] text-on-surface">Source Evidence</h2>
    </div>
    
    <div id="evidence-container" class="flex-1 overflow-y-auto p-4 flex flex-col gap-4">
        <p class="font-mono-data text-on-surface-variant text-sm text-center mt-10">Run a query to see raw evidence.</p>
    </div>
</aside>
</main>

<script>
    const searchInput = document.getElementById('search-input');
    
    // Allow pressing Enter to search
    searchInput.addEventListener('keypress', function (e) {
        if (e.key === 'Enter') {
            triggerSearch();
        }
    });

    async function triggerSearch() {
        const query = searchInput.value.trim();
        if(!query) return;

        // UI Loading State
        document.getElementById('insight-container').classList.add('hidden');
        document.getElementById('loading-state').classList.remove('hidden');
        document.getElementById('evidence-container').innerHTML = '<p class="font-mono-data text-on-surface-variant text-sm text-center mt-10">Fetching evidence...</p>';

        try {
            // Updated to use relative path so it works everywhere
            const response = await fetch('/api/search', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ query: query })
            });
            
            const data = await response.json();
            renderResults(data);
            
        } catch (error) {
            console.error('Error fetching insights:', error);
            document.getElementById('insight-summary').innerText = "Error connecting to the Discovery Engine Backend.";
        } finally {
            document.getElementById('loading-state').classList.add('hidden');
            document.getElementById('insight-container').classList.remove('hidden');
        }
    }

    function renderResults(data) {
        // 1. Render Summary
        document.getElementById('insight-summary').innerText = data.insight.summary_text;
        
        // 2. Render Findings
        const findingsHTML = data.insight.findings.map(f => {
            const isHigh = f.confidence.toLowerCase() === 'high';
            const colorClass = isHigh ? 'green' : 'orange';
            const icon = isHigh ? 'check' : 'warning';
            
            return `
            <div class="bg-[#09090b] border border-[#27272a] rounded p-4 flex gap-4 items-start">
                <div class="w-6 h-6 rounded-full bg-${colorClass}-500/10 flex items-center justify-center shrink-0 mt-0.5">
                    <span class="material-symbols-outlined text-${colorClass}-500 text-[14px]">${icon}</span>
                </div>
                <div class="flex-1">
                    <div class="flex items-center justify-between mb-1">
                        <h3 class="font-body-base font-semibold text-on-surface">${f.title}</h3>
                        <span class="font-mono-label text-[10px] text-${colorClass}-400 bg-${colorClass}-500/10 px-2 py-0.5 rounded border border-${colorClass}-500/20">${f.confidence} Confidence</span>
                    </div>
                    <p class="font-body-sm text-on-surface-variant">${f.description}</p>
                </div>
            </div>`;
        }).join('');
        
        document.getElementById('findings-list').innerHTML = findingsHTML;

        // 3. Render Metadata
        document.getElementById('meta-badge').classList.remove('hidden');
        document.getElementById('meta-text').innerText = `Analyzed ${data.stats.reviews_analyzed} relevant reviews using ${data.stats.model_used}`;

        // 4. Render Evidence (Right Panel)
        const evidenceHTML = data.evidence.map(e => {
            const brandColor = e.app.toLowerCase() === 'zepto' ? '#a855f7' : '#3b82f6';
            return `
            <div class="receipt-card rounded flex flex-col hover:border-outline transition-colors cursor-pointer group">
                <div class="p-3 flex justify-between items-start">
                    <div class="flex items-center gap-2">
                        <span class="font-mono-label text-[10px] bg-[${brandColor}]/20 text-[${brandColor}] px-1.5 py-0.5 rounded border border-[${brandColor}]/30">${e.app}</span>
                        <span class="font-mono-label text-[10px] text-outline-variant">${e.date}</span>
                    </div>
                    <div class="flex items-center text-orange-400">
                        <span class="material-symbols-outlined text-[12px]" style="font-variation-settings: 'FILL' 1;">star</span>
                        <span class="font-mono-label text-[10px] ml-1">${e.rating}</span>
                    </div>
                </div>
                <div class="receipt-divider mx-3"></div>
                <div class="p-3">
                    <p class="font-mono-data text-[12px] text-on-surface-variant leading-relaxed group-hover:text-on-surface transition-colors">
                        "${e.text}"
                    </p>
                </div>
            </div>`;
        }).join('');
        
        document.getElementById('evidence-container').innerHTML = `
            <div class="bg-[#09090b] border border-[#27272a] rounded p-3 flex items-start gap-3">
                <div class="w-8 h-8 rounded bg-primary-container/20 border border-primary/30 flex items-center justify-center shrink-0">
                    <span class="material-symbols-outlined text-primary text-[18px]">account_tree</span>
                </div>
                <div class="flex flex-col">
                    <span class="font-label-caps text-outline-variant mb-1">VALIDATION SCORECARD</span>
                    <span class="font-body-sm font-medium text-on-surface">Evidence Retrieved: ${data.evidence.length} rows</span>
                </div>
            </div>
            <div class="w-full h-px bg-outline-variant/50 my-1"></div>
            ${evidenceHTML}
        `;
    }
</script>
</body></html>
"""

@app.get("/")
async def serve_ui():
    return HTMLResponse(content=html_content)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)