# External Tools Usage in AgriAssist

## Overview
This document details all external tools, libraries, and APIs used in the AgriAssist multi-agent system and how they're integrated.

---

## 1. **OpenWeatherMap API** 🌤️

### Purpose
Provides real-time weather data and forecasts for agricultural planning.

### Integration Type
**Direct API calls via HTTP (NOT MCP)**

### Location
- **File**: `adk_agents/weather/agent.py`
- **Function**: `get_weather_data()`, `get_weather_forecast()`

### Implementation
```python
import httpx

def get_weather_data(location: str) -> Dict[str, Any]:
    """Fetch weather data via OpenWeatherMap API"""
    params = {
        "q": location,
        "appid": settings.openweather_api_key,
        "units": "metric"
    }
    
    with httpx.Client(timeout=10.0) as client:
        response = client.get(
            f"{settings.openweather_base_url}/weather",
            params=params
        )
        response.raise_for_status()
        data = response.json()
        
        return {
            "temperature": data["main"]["temp"],
            "humidity": data["main"]["humidity"],
            "weather": data["weather"][0]["description"],
            "wind_speed": data["wind"]["speed"],
            "source": "OpenWeatherMap",
            "confidence": 0.95
        }
```

### Configuration
**File**: `config/settings.py`
```python
openweather_api_key: str = os.getenv("OPENWEATHER_API_KEY", "")
openweather_base_url: str = "https://api.openweathermap.org/data/2.5"
```

### Data Returned
- Current temperature (°C)
- Humidity (%)
- Weather description
- Wind speed (m/s)
- Atmospheric pressure
- Cloud coverage

### Usage in System
- **Weather Agent** calls this tool to fetch location-specific weather
- Data flows to other agents via **state context sharing**
- **Validator Agent** cross-checks temperature/humidity ranges

---

## 2. **ChromaDB Vector Database** 🗄️

### Purpose
Stores and retrieves agricultural knowledge using semantic search (RAG).

### Integration Type
**Direct library integration via LangChain**

### Location
- **Population Script**: `scripts/populate_sample_data.py`
- **RAG Agent**: `langchain_agents/rag_researcher/agent.py`

### Implementation

#### A. Data Population
**File**: `scripts/populate_sample_data.py`
```python
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings

# Initialize embeddings
embeddings = HuggingFaceEmbeddings(
    model_name="all-MiniLM-L6-v2"
)

# Create vector store
vectorstore = Chroma.from_documents(
    documents=split_docs,
    embedding=embeddings,
    persist_directory=str(settings.chroma_persist_dir),
    collection_name="agricultural_knowledge"
)
```

#### B. RAG Retrieval
**File**: `langchain_agents/rag_researcher/agent.py`
```python
# Load existing vector store
vectorstore = Chroma(
    persist_directory=str(settings.chroma_persist_dir),
    embedding_function=embeddings,
    collection_name="agricultural_knowledge"
)

# Initialize retriever
retriever = vectorstore.as_retriever(search_kwargs={"k": 5})

def retrieve_agricultural_knowledge(query: str) -> Dict[str, Any]:
    """Retrieve relevant documents from ChromaDB"""
    # Retrieve relevant documents
    docs = retriever.get_relevant_documents(query)
    
    # Combine context
    context = "\n\n".join([doc.page_content for doc in docs])
    
    # Use LLM to generate answer
    answer = llm.predict(prompt)
    
    return {
        "status": "success",
        "answer": answer,
        "sources": [{"content": doc.page_content, "metadata": doc.metadata} 
                    for doc in docs],
        "confidence": 0.85
    }
```

### Data Stored
- **15+ Agricultural Documents**:
  - Crop advisories
  - Fertilizer guides
  - Government schemes (PM-KISAN, etc.)
  - Pest control methods
  - Soil health management

### Storage Location
```
data/
└── chroma_db/
    ├── chroma.sqlite3              [SQLite database]
    └── 2588eb41-.../                [Vector embeddings]
```

### Embeddings Model
**HuggingFace all-MiniLM-L6-v2**
- 384-dimensional embeddings
- Sentence transformers
- Optimized for semantic similarity

### Usage in System
- **RAG Researcher Agent** (LangChain A2A Server, Port 8001)
- Called by **Orchestrator** via A2A protocol
- Returns top 5 relevant documents with metadata
- Context fed to **Gemini LLM** for answer generation

---

## 3. **Helsinki-NLP Translation Models** 🌐

### Purpose
Bilingual support (English ↔ Hindi) for farmer-friendly output.

### Integration Type
**Direct library integration via HuggingFace Transformers**

### Location
**File**: `langchain_agents/translation/agent.py`

### Implementation
```python
from transformers import MarianMTModel, MarianTokenizer

# Load English → Hindi model
model_en_hi = MarianMTModel.from_pretrained(
    "Helsinki-NLP/opus-mt-en-hi"
)
tokenizer_en_hi = MarianTokenizer.from_pretrained(
    "Helsinki-NLP/opus-mt-en-hi"
)

# Load Hindi → English model
model_hi_en = MarianMTModel.from_pretrained(
    "Helsinki-NLP/opus-mt-hi-en"
)
tokenizer_hi_en = MarianTokenizer.from_pretrained(
    "Helsinki-NLP/opus-mt-hi-en"
)

def translate_text(text: str, source_lang: str, target_lang: str):
    """Translate between English and Hindi"""
    if source_lang == "en" and target_lang == "hi":
        # English to Hindi
        inputs = tokenizer_en_hi(text, return_tensors="pt", 
                                 padding=True, truncation=True, max_length=512)
        outputs = model_en_hi.generate(**inputs)
        translated = tokenizer_en_hi.decode(outputs[0], skip_special_tokens=True)
        
    elif source_lang == "hi" and target_lang == "en":
        # Hindi to English
        inputs = tokenizer_hi_en(text, return_tensors="pt",
                                 padding=True, truncation=True, max_length=512)
        outputs = model_hi_en.generate(**inputs)
        translated = tokenizer_hi_en.decode(outputs[0], skip_special_tokens=True)
    
    return {
        "status": "success",
        "translated_text": translated,
        "source_lang": source_lang,
        "target_lang": target_lang,
        "confidence": 0.90
    }
```

### Models Used
1. **opus-mt-en-hi**: English → Hindi
2. **opus-mt-hi-en**: Hindi → English

### Features
- Neural machine translation
- OPUS corpus trained
- Optimized for Indian languages
- Handles agricultural terminology

### Usage in System
- **Translation Agent** (LangChain A2A Server, Port 8002)
- Called by **Orchestrator** after validation
- Provides bilingual final output
- Supports farmer queries in Hindi

---

## 4. **Google Gemini API** 🤖

### Purpose
Large Language Model for agent reasoning and response generation.

### Integration Type
**Direct API calls via Google AI Studio SDK**

### Location
- **ADK Agents**: All 6 agents use Gemini
- **LangChain RAG Agent**: `langchain_agents/rag_researcher/agent.py`

### Implementation

#### A. ADK Agents
**File**: `adk_agents/weather/agent.py` (example)
```python
from google.adk.agents import Agent

weather_agent = Agent(
    name="weather_agent",
    model=settings.gemini_model,  # "gemini-1.5-flash"
    description="Provides weather information",
    instruction="You are a weather specialist...",
    tools=[get_weather_data, get_weather_forecast],
)
```

#### B. LangChain Integration
**File**: `langchain_agents/rag_researcher/agent.py`
```python
from langchain_google_genai import ChatGoogleGenerativeAI

llm = ChatGoogleGenerativeAI(
    model=settings.gemini_model,
    google_api_key=settings.google_api_key,
    temperature=0.2
)

# Use in RAG pipeline
answer = llm.predict(prompt)
```

### Model Configuration
**File**: `config/settings.py`
```python
google_api_key: str = os.getenv("GOOGLE_API_KEY", "")
gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
```

### Agent-Specific Settings
```python
AGENT_CONFIGS = {
    "orchestrator": {"model": "gemini-1.5-flash", "temperature": 0.3},
    "planner": {"model": "gemini-1.5-flash", "temperature": 0.2},
    "weather": {"model": "gemini-1.5-flash", "temperature": 0.1},
    "pest_disease": {"model": "gemini-1.5-flash", "temperature": 0.2},
    "fertilizer": {"model": "gemini-1.5-flash", "temperature": 0.2},
    "validator": {"model": "gemini-1.5-flash", "temperature": 0.1},
}
```

### Usage in System
- **All ADK agents** use Gemini for reasoning
- **RAG Agent** uses Gemini to synthesize retrieved context
- Function calling for tool invocation
- Temperature tuning per agent role

---

## 5. **HTTPX Library** 🌐

### Purpose
Asynchronous HTTP client for API calls and A2A communication.

### Integration Type
**Direct library integration**

### Location
Used in 4 files:
1. `adk_agents/orchestrator/agent.py` - A2A calls to LangChain agents
2. `adk_agents/weather/agent.py` - OpenWeatherMap API
3. `adk_agents/fertilizer/agent.py` - Soil data APIs (planned)
4. `langchain_agents/market_price/agent.py` - Market price APIs

### Implementation Example

#### A. A2A Communication
**File**: `adk_agents/orchestrator/agent.py`
```python
import httpx

def call_rag_agent_a2a(query: str, context: Dict[str, Any]):
    """Call RAG Agent via A2A protocol"""
    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.post(
                f"{settings.rag_agent_a2a_url}/invoke",  # http://localhost:8001
                json={"query": query, "context": context}
            )
            response.raise_for_status()
            result = response.json()
            
            # Track latency
            latency_ms = response.elapsed.total_seconds() * 1000
            callback.on_tool_call("rag_agent_a2a", {...}, result, latency_ms)
            
            return result
    except Exception as e:
        callback.on_error(f"A2A call failed: {str(e)}")
        return {"status": "error", "error": str(e)}
```

#### B. External API Calls
**File**: `adk_agents/weather/agent.py`
```python
with httpx.Client(timeout=10.0) as client:
    response = client.get(
        f"{settings.openweather_base_url}/weather",
        params={"q": location, "appid": api_key, "units": "metric"}
    )
    response.raise_for_status()
    data = response.json()
```

### Features Used
- ✅ Timeout configuration
- ✅ Error handling with `raise_for_status()`
- ✅ JSON serialization/deserialization
- ✅ Latency tracking via `response.elapsed`
- ✅ Context manager for connection pooling

---

## 6. **FastAPI Framework** 🚀

### Purpose
Creates A2A servers for LangChain agents to enable inter-framework communication.

### Integration Type
**Web framework for A2A protocol servers**

### Location
All 3 LangChain agents:
1. `langchain_agents/rag_researcher/agent.py` (Port 8001)
2. `langchain_agents/translation/agent.py` (Port 8002)
3. `langchain_agents/market_price/agent.py` (Port 8003)

### Implementation Example
**File**: `langchain_agents/rag_researcher/agent.py`
```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn

app = FastAPI(title="RAG Researcher Agent A2A Server")

class RAGRequest(BaseModel):
    query: str
    context: Dict[str, Any] = {}

class RAGResponse(BaseModel):
    status: str
    query: str
    answer: str
    sources: List[Dict[str, Any]]
    confidence: float

@app.post("/invoke", response_model=RAGResponse)
async def invoke_rag_agent(request: RAGRequest):
    """A2A endpoint for RAG agent"""
    try:
        result = retrieve_agricultural_knowledge(request.query, request.context)
        return RAGResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/health")
async def health_check():
    return {"status": "healthy", "agent": "rag_researcher"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8001)
```

### Endpoints Created
| Agent | Port | Endpoints |
|-------|------|-----------|
| RAG Researcher | 8001 | `/invoke`, `/health` |
| Translation | 8002 | `/invoke`, `/health` |
| Market Price | 8003 | `/invoke`, `/health` |

### Features Used
- ✅ Pydantic request/response validation
- ✅ Automatic OpenAPI documentation
- ✅ Exception handling
- ✅ Health check endpoints
- ✅ JSON serialization

### Startup
**File**: `scripts/start_langchain_a2a.py`
```python
# Starts all 3 FastAPI servers in separate processes
```

---

## 7. **Pydantic Models** ✅

### Purpose
Data validation and structured output for A2A communication.

### Integration Type
**Direct library integration**

### Location
All LangChain A2A agents use Pydantic models.

### Implementation Examples

#### RAG Agent Models
```python
from pydantic import BaseModel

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
```

#### Translation Agent Models
```python
class TranslationRequest(BaseModel):
    text: str
    source_lang: str
    target_lang: str

class TranslationResponse(BaseModel):
    status: str
    original_text: str
    translated_text: str
    source_lang: str
    target_lang: str
    model: str
    confidence: float
```

#### Market Price Agent Models
```python
class MarketPriceRequest(BaseModel):
    crop: str
    location: str

class MarketPriceResponse(BaseModel):
    status: str
    crop: str
    location: str
    modal_price: float
    min_price: float
    max_price: float
    trend: str
    confidence: float
```

### Benefits
- ✅ Automatic type validation
- ✅ JSON schema generation
- ✅ API documentation
- ✅ Error messages for invalid data

---

## 8. **HuggingFace Sentence Transformers** 🔢

### Purpose
Generate embeddings for semantic search in ChromaDB.

### Integration Type
**Direct library integration**

### Location
- `scripts/populate_sample_data.py`
- `langchain_agents/rag_researcher/agent.py`

### Implementation
```python
from langchain_community.embeddings import HuggingFaceEmbeddings

embeddings = HuggingFaceEmbeddings(
    model_name="all-MiniLM-L6-v2"
)

# Used in ChromaDB
vectorstore = Chroma.from_documents(
    documents=split_docs,
    embedding=embeddings,
    persist_directory="data/chroma_db"
)
```

### Model Details
- **Model**: `sentence-transformers/all-MiniLM-L6-v2`
- **Dimensions**: 384
- **Speed**: Fast (optimized for CPU)
- **Use Case**: Semantic similarity search

### Why This Model?
- ✅ No API key required
- ✅ Runs locally (offline capable)
- ✅ Good balance of speed/accuracy
- ✅ Suitable for agricultural domain

---

## 9. **LangChain Framework** ⛓️

### Purpose
RAG pipeline orchestration and document processing.

### Integration Type
**Framework for RAG agent**

### Location
`langchain_agents/rag_researcher/agent.py`

### Components Used

#### A. Document Loaders
```python
from langchain_community.document_loaders import TextLoader, DirectoryLoader

loader = DirectoryLoader(
    "data/raw_data",
    glob="**/*.txt",
    loader_cls=TextLoader
)
documents = loader.load()
```

#### B. Text Splitters
```python
from langchain.text_splitter import RecursiveCharacterTextSplitter

text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200
)
split_docs = text_splitter.split_documents(documents)
```

#### C. Vector Store Integration
```python
from langchain_community.vectorstores import Chroma

vectorstore = Chroma(...)
retriever = vectorstore.as_retriever(search_kwargs={"k": 5})
```

#### D. LLM Integration
```python
from langchain_google_genai import ChatGoogleGenerativeAI

llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash")
```

### RAG Pipeline
```
User Query
    ↓
[Embedding Model] → Query vector
    ↓
[ChromaDB Retriever] → Top 5 similar docs
    ↓
[Context Assembly] → Combined text
    ↓
[Gemini LLM] → Answer generation
    ↓
Response with sources
```

---

## Summary Table

| Tool/Library | Type | Purpose | Integration | MCP? |
|--------------|------|---------|-------------|------|
| **OpenWeatherMap API** | External API | Weather data | HTTP via httpx | ❌ No |
| **ChromaDB** | Database | Vector storage | Direct library | ❌ No |
| **Helsinki-NLP Models** | ML Model | Translation | Transformers | ❌ No |
| **Google Gemini** | LLM API | Agent reasoning | Google SDK | ❌ No |
| **HTTPX** | HTTP Client | API calls, A2A | Direct library | N/A |
| **FastAPI** | Web Framework | A2A servers | Direct framework | N/A |
| **Pydantic** | Validation | Data models | Direct library | N/A |
| **HuggingFace Embeddings** | ML Model | Embeddings | Direct library | ❌ No |
| **LangChain** | Framework | RAG pipeline | Direct framework | N/A |

---

## Key Findings

### ✅ What's Working
1. **9 External Tools** actively used in the system
2. **Direct integrations** with proper error handling
3. **Context sharing** between tools via state management
4. **Structured output** using Pydantic models

### ⚠️ What's Missing
1. **MCP Protocol**: None of the external tools use MCP
2. **Planned MCP Servers**: Empty folders exist but no implementation
3. **Direct API calls**: Weather, Soil data bypass MCP architecture

### 🔧 Recommended Actions
To meet full criteria compliance, implement MCP wrappers for:
1. **Weather Tool** → MCP Weather Server
2. **Soil Data Tool** → MCP Soil Server
3. Use `fastmcp` library to create MCP-compliant tool servers
4. Update agents to call MCP servers instead of direct APIs

---

**Document Created**: November 18, 2025  
**Project**: AgriAssist Multi-Agent System  
**Status**: Tools actively used, MCP implementation pending
