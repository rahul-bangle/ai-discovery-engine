# AI Powered Discovery Engine

A production-grade Retrieval-Augmented Generation (RAG) system for analyzing user feedback at scale.

## Setup Instructions

1. **Install Dependencies:**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

2. **Environment Variables:**
   Create a `.env` file in the backend directory with your API keys:
   ```env
   GROQ_API_KEY=your-groq-key
   NVIDIA_API_KEY=your-nvidia-nim-key
   ```

3. **Run the Data Pipeline (One-Time Setup):**
   ```bash
   # Collect reviews from Play Store
   python phase1_collect.py
   
   # Generate Embeddings into ChromaDB
   python phase2_embed.py
   
   # (Optional) Run offline clustering
   python phase3_themes.py
   ```

4. **Start the API Server & UI:**
   ```bash
   uvicorn app:app --host 127.0.0.1 --port 8000
   ```
   Open `http://127.0.0.1:8000` in your browser.