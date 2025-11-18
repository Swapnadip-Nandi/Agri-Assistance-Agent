"""
RAG Researcher Agent with A2A Server
Retrieves agricultural knowledge from ChromaDB vector store
"""
import sys
from pathlib import Path
from typing import Dict, Any, List
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_core.prompts import ChatPromptTemplate
from config.settings import settings
from tools.callbacks.json_logger import JSONTimeSeriesLogger, AgriAssistCallback


# Initialize logger
logger = JSONTimeSeriesLogger(settings.log_dir)
callback = AgriAssistCallback(logger, "rag_researcher", "langchain")


# Initialize embeddings and vector store (using HuggingFace to avoid API quota)
embeddings = HuggingFaceEmbeddings(
    model_name="all-MiniLM-L6-v2"
)

vectorstore = Chroma(
    persist_directory=str(settings.chroma_persist_dir),
    embedding_function=embeddings,
    collection_name="agricultural_knowledge"
)

# Initialize LLM
llm = ChatGoogleGenerativeAI(
    model=settings.gemini_model,
    google_api_key=settings.google_api_key,
    temperature=0.2
)

# Initialize retriever
retriever = vectorstore.as_retriever(search_kwargs={"k": 5})


def retrieve_agricultural_knowledge(query: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Retrieve relevant agricultural knowledge from vector store
    
    Args:
        query: User query
        context: Additional context (location, crop, etc.)
    
    Returns:
        RAG results with source documents
    """
    try:
        # Add context to query if provided
        enhanced_query = query
        if context:
            context_str = ", ".join([f"{k}: {v}" for k, v in context.items() if v])
            enhanced_query = f"{query} (Context: {context_str})"
        
        # Retrieve relevant documents
        docs = retriever.get_relevant_documents(enhanced_query)
        
        # Combine context from documents
        context = "\n\n".join([doc.page_content for doc in docs])
        
        # Create prompt and get answer from LLM
        prompt = f"""You are an agricultural knowledge expert. Use the following context to answer the question.
If you don't know the answer based on the context, say so clearly.

Context: {context}

Question: {enhanced_query}

Provide a detailed, accurate answer:"""
        
        answer = llm.predict(prompt)
        
        # Extract source documents
        sources = [
            {
                "content": doc.page_content[:300],
                "metadata": doc.metadata
            }
            for doc in docs
        ]
        
        response = {
            "status": "success",
            "query": query,
            "answer": answer,
            "sources": sources,
            "num_sources": len(sources),
            "confidence": 0.85  # Can be calculated based on retrieval scores
        }
        
        callback.on_tool_call(
            tool_name="retrieve_agricultural_knowledge",
            tool_input={"query": query, "context": context},
            tool_output=response,
            latency_ms=0
        )
        
        return response
        
    except Exception as e:
        callback.on_error(f"RAG retrieval failed: {str(e)}")
        return {
            "status": "error",
            "query": query,  # Add missing field
            "error": str(e),
            "answer": "Unable to retrieve information",
            "sources": [],
            "num_sources": 0,  # Add missing field
            "confidence": 0.0
        }


# ============================================
# A2A Server Setup
# ============================================

app = FastAPI(title="RAG Researcher Agent A2A Server")


class RAGRequest(BaseModel):
    query: str
    context: Dict[str, Any] = {}


class RAGResponse(BaseModel):
    status: str
    query: str
    answer: str
    sources: List[Dict[str, Any]]
    num_sources: int
    confidence: float


@app.post("/invoke", response_model=RAGResponse)
async def invoke_rag_agent(request: RAGRequest):
    """
    A2A endpoint for RAG agent
    """
    try:
        event_id = callback.on_agent_start({"query": request.query, "context": request.context})
        
        result = retrieve_agricultural_knowledge(request.query, request.context)
        
        callback.on_agent_end(result, event_id)
        
        return RAGResponse(**result)
    except Exception as e:
        callback.on_error(str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    return {"status": "healthy", "agent": "rag_researcher"}


if __name__ == "__main__":
    print(f"Starting RAG Researcher A2A Server on port 8001...")
    uvicorn.run(app, host="0.0.0.0", port=8001)
