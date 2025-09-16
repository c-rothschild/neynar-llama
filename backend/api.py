# api.py
# FastAPI server to expose the Neynar RAG agent as an API endpoint

import os
import asyncio
from typing import Dict, Any, List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

from neynar_rag_agent import configure_llama_index, load_index, make_agent

# ---------- Models ----------

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None

class ChatResponse(BaseModel):
    response: str
    sources: List[Dict[str, str]]
    session_id: Optional[str] = None
    thinking_steps: Optional[List[str]] = None

class HealthResponse(BaseModel):
    status: str
    message: str

# ---------- Global Agent Instance ----------

agent_instance = None
PERSIST_DIR = os.environ.get("NEYNAR_RAG_PERSIST", "./storage")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    global agent_instance
    try:
        print("[api] Initializing Neynar RAG agent...")
        configure_llama_index()
        index = load_index(PERSIST_DIR)
        agent_instance = make_agent(index)
        print("[api] Agent initialized successfully!")
    except Exception as e:
        print(f"[api] ERROR: Failed to initialize agent: {e}")
        print("[api] API will start but chat functionality will be limited")
        agent_instance = None
    yield
    # Shutdown
    print("[api] Shutting down...")

# ---------- FastAPI App ----------

app = FastAPI(
    title="Neynar RAG Agent API",
    description="API for the Neynar RAG + Vibecode Agent",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware for frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],  # Next.js dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------- API Endpoints ----------

@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    return HealthResponse(
        status="healthy",
        message="Neynar RAG Agent API is running"
    )

@app.post("/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    """Main chat endpoint that processes user messages"""
    if not agent_instance:
        raise HTTPException(status_code=500, detail="Agent not initialized")
    
    try:
        # Run the agent with the user message
        response = await agent_instance.run(request.message)
        
        # Extract response content
        response_content = response.response.content.strip() if hasattr(response.response, 'content') else str(response.response).strip()
        
        # Extract sources
        sources = []
        if hasattr(response, "source_nodes") and response.source_nodes:
            for node in response.source_nodes[:4]:  # Limit to top 4 sources
                meta = node.metadata or {}
                source_url = meta.get("source") or meta.get("url") or "(unknown)"
                source_title = meta.get("title", "")
                sources.append({
                    "url": source_url,
                    "title": source_title
                })
        
        # For now, we don't have access to the thinking steps from the agent
        # This would require modifying the agent to capture intermediate steps
        thinking_steps = None
        
        return ChatResponse(
            response=response_content,
            sources=sources,
            session_id=request.session_id,
            thinking_steps=thinking_steps
        )
        
    except Exception as e:
        print(f"[api] Error processing chat: {e}")
        raise HTTPException(status_code=500, detail=f"Error processing message: {str(e)}")

@app.get("/")
async def root():
    """Root endpoint with API info"""
    return {
        "message": "Neynar RAG Agent API",
        "version": "1.0.0",
        "endpoints": {
            "chat": "/chat",
            "health": "/health"
        }
    }

# ---------- Server Configuration ----------

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8000))
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=port,
        reload=True,
        log_level="info"
    )
