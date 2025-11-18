# AgriAssist: A Reliable Multi-Agent System for Farmers

## 1. Problem Statement
Agriculture remains one of the most crucial yet vulnerable sectors in India. Farmers often face critical decision-making challenges due to:
- Lack of timely and region-specific information on weather, soil health, and crop suitability
- Difficulty in interpreting technical reports and government schemes written in complex language
- Fragmented knowledge sources—data on fertilizers, crop prices, and pest control exist across different portals
- Over-reliance on AI chatbots that often hallucinate or give inaccurate advice, potentially harming yield and livelihood

To address these challenges, AgriAssist aims to build an intelligent multi-agent AI system that provides verified, domain-specific, and localized advice to farmers through RAG (Retrieval-Augmented Generation).

---

## 2. System Architecture Overview

### 2.1 Technology Stack
- **Agentic Frameworks**: Google ADK (primary) + LangChain (RAG & specialized agents)
- **LLM Model**: Gemini 1.5 Flash (via Google AI Studio)
- **Vector Database**: ChromaDB (persistent storage)
- **Agent Communication**: A2A Protocol (Agent-to-Agent communication)
- **Tool Integration**: MCP (Model Context Protocol) for external APIs
- **Logging**: Custom callback-based JSON time-series logging + LangSmith
- **Translation**: Helsinki-NLP models (English ↔ Hindi)
- **Python Version**: 3.13.5

### 2.2 Multi-Agent Architecture

#### **ADK Agents (6 agents)** - Run via `adk web`
1. **Orchestrator Agent** (Root Agent)
   - Coordinates entire workflow
   - Manages parallel and sequential execution
   - Calls LangChain agents via A2A protocol
   
2. **Planner Agent**
   - Decomposes farmer queries into subtasks
   - Creates execution plan with priorities
   - Determines which agents to invoke

3. **Weather Agent**
   - Fetches real-time weather data via MCP
   - Provides location-specific forecasts
   - Integrates OpenWeatherMap API

4. **Pest & Disease Identifier Agent**
   - Identifies crop pests and diseases
   - Suggests treatment methods
   - Uses RAG for pest control knowledge

5. **Fertilizer Recommendation Agent**
   - Recommends fertilizers based on soil and crop
   - Provides dosage and timing advice
   - Uses soil data from MCP tools

6. **Validator Agent**
   - Cross-validates all agent outputs
   - Checks for hallucinations and inconsistencies
   - Assigns confidence scores
   - Verifies against trusted sources

#### **LangChain Agents (3 agents)** - Exposed via A2A Protocol
1. **RAG Researcher Agent** (A2A Server)
   - Retrieves relevant agricultural knowledge from ChromaDB
   - Searches government schemes, crop advisories
   - Provides context-enriched responses

2. **Translation Agent** (A2A Server)
   - Translates English ↔ Hindi
   - Uses Helsinki-NLP models
   - Ensures farmer-friendly language

3. **Market Price Analyzer Agent** (A2A Server)
   - Fetches crop prices from data.gov.in APIs
   - Analyzes market trends
   - Provides selling recommendations

### 2.3 Workflow & Execution Pattern

```
User Query (Hindi/English)
    ↓
[Orchestrator Agent] (ADK Root)
    ↓
[Planner Agent] → Creates execution plan
    ↓
┌─────────────────────────────────────────┐
│   PARALLEL EXECUTION (Step 1)          │
│  ┌────────────────┐  ┌───────────────┐ │
│  │ Weather Agent  │  │ RAG Researcher│ │
│  │     (ADK)      │  │  (LangChain)  │ │
│  │                │  │   via A2A     │ │
│  └────────────────┘  └───────────────┘ │
└─────────────────────────────────────────┘
    ↓
[SEQUENTIAL EXECUTION (Step 2)]
    ↓
[Pest & Disease Agent] (ADK)
    ↓
[Fertilizer Agent] (ADK)
    ↓
[Market Price Analyzer] (LangChain via A2A)
    ↓
[Validator Agent] (ADK) → Cross-validation
    ↓
[Translation Agent] (LangChain via A2A) → English & Hindi
    ↓
[Output Formatter Agent] (ADK) → Structured JSON/Markdown
    ↓
Final Response (English + Hindi with confidence scores)
```

---

## 3. Technical Implementation Details

### 3.1 MCP Tool Architecture (Best Practice: Hybrid Approach)

**Separate MCP Servers** (for complex, stateful operations):
1. **Weather MCP Server** (`fastmcp`)
   - OpenWeatherMap API integration
   - Caching for repeated queries
   - Rate limiting

2. **Soil Data MCP Server** (`fastmcp`)
   - ISRIC SoilGrids API
   - Location-based soil queries

3. **Web Scraper MCP Server** (`fastmcp`)
   - Government schemes scraping (agricoop.gov.in, pmkisan.gov.in)
   - Agricultural advisory scraping (ICAR)
   - data.gov.in API integration

**Direct Function Tools** (for simple operations):
- Translation functions (within LangChain agent)
- Data formatting utilities
- Validation helper functions

### 3.2 RAG Pipeline (ChromaDB - Best Practice)

**Why ChromaDB?**
- Persistent storage (survives restarts)
- Excellent for document-heavy RAG
- Easy integration with LangChain
- Metadata filtering support

**RAG Architecture**:
```
Data Sources → Document Loaders → Text Splitters → Embeddings → ChromaDB
                                                                      ↓
Farmer Query → Query Embedding → Semantic Search → Top-K Docs → LLM Context
```

**Data Sources**:
- Government agricultural schemes (PDFs/web pages)
- Crop advisory documents
- Fertilizer/pesticide information
- Pest control knowledge base
- Sample agricultural Q&A pairs

**Embeddings**: `sentence-transformers/all-MiniLM-L6-v2` (as per env config)

### 3.3 Callback-Based Logging (Best Practice: Centralized + Distributed)

**Architecture**:
```
Each Agent → Custom Callback Handler → JSON Logger → Time-Series DB (JSON files)
                    ↓
              LangSmith (Cloud Tracing)
```

**Log Structure** (JSON format):
```json
{
  "timestamp": "2025-11-18T10:30:45.123Z",
  "agent_name": "weather_agent",
  "agent_type": "adk",
  "event_type": "tool_call",
  "session_id": "uuid-1234",
  "input": {...},
  "output": {...},
  "latency_ms": 234,
  "status": "success",
  "confidence": 0.92,
  "metadata": {...}
}
```

**Features**:
- Real-time JSON streaming to file
- Rotating log files (daily)
- LangSmith integration for ADK/LangChain agents
- Event tracking: agent_start, tool_call, llm_call, validation, agent_end
- Error tracking with stack traces

### 3.4 A2A Protocol Setup

**LangChain Agents as A2A Servers**:
```python
# Each LangChain agent exposes A2A endpoint
# ADK agents consume via A2A client

LangChain Agent → FastAPI/gRPC Server → A2A Protocol → ADK Client
```

**Communication Flow**:
```
ADK Orchestrator → HTTP/gRPC → LangChain RAG Agent (localhost:8001)
                              → Translation Agent (localhost:8002)
                              → Market Price Agent (localhost:8003)
```

### 3.5 State Management & Memory

**ADK Agents**: Use built-in State object for context sharing
```python
state = {
    "farmer_query": "...",
    "location": "...",
    "crop_type": "...",
    "weather_data": {...},
    "rag_context": {...},
    "recommendations": {...}
}
```

**LangChain Agents**: Use ConversationBufferMemory for session persistence

---

## 4. Project Folder Structure

```
Agri-Assist Draft-3/
│
├── adk_agents/                      # ADK agents (run via: adk web)
│   ├── __init__.py
│   ├── orchestrator/
│   │   ├── __init__.py
│   │   ├── agent.py                 # Root orchestrator agent
│   │   └── .env
│   ├── planner/
│   │   ├── __init__.py
│   │   ├── agent.py
│   │   └── prompts.py
│   ├── weather/
│   │   ├── __init__.py
│   │   ├── agent.py
│   │   └── tools.py
│   ├── pest_disease/
│   │   ├── __init__.py
│   │   ├── agent.py
│   │   └── knowledge_base.py
│   ├── fertilizer/
│   │   ├── __init__.py
│   │   ├── agent.py
│   │   └── recommendations.py
│   └── validator/
│       ├── __init__.py
│       ├── agent.py
│       └── validation_rules.py
│
├── langchain_agents/                # LangChain agents with A2A
│   ├── __init__.py
│   ├── rag_researcher/
│   │   ├── __init__.py
│   │   ├── agent.py                 # RAG agent with A2A server
│   │   ├── vector_store.py
│   │   └── a2a_server.py
│   ├── translation/
│   │   ├── __init__.py
│   │   ├── agent.py
│   │   ├── translator.py            # Helsinki-NLP models
│   │   └── a2a_server.py
│   └── market_price/
│       ├── __init__.py
│       ├── agent.py
│       ├── price_fetcher.py
│       └── a2a_server.py
│
├── mcp_servers/                     # MCP servers (FastMCP)
│   ├── __init__.py
│   ├── weather_server/
│   │   ├── __init__.py
│   │   ├── server.py                # Weather MCP server
│   │   └── config.json
│   ├── soil_data_server/
│   │   ├── __init__.py
│   │   ├── server.py
│   │   └── config.json
│   └── web_scraper_server/
│       ├── __init__.py
│       ├── server.py                # Gov schemes scraper
│       ├── scrapers.py
│       └── config.json
│
├── tools/                           # Shared utilities
│   ├── __init__.py
│   ├── callbacks/
│   │   ├── __init__.py
│   │   ├── json_logger.py          # Custom JSON callback
│   │   └── langsmith_callback.py
│   ├── validators/
│   │   ├── __init__.py
│   │   ├── hallucination_checker.py
│   │   └── confidence_scorer.py
│   └── formatters/
│       ├── __init__.py
│       ├── output_formatter.py
│       └── templates.py
│
├── data/                            # RAG data & vector store
│   ├── chroma_db/                   # ChromaDB persistent storage
│   ├── raw_data/
│   │   ├── government_schemes/      # PDFs, text files
│   │   ├── crop_advisories/
│   │   ├── fertilizer_guides/
│   │   └── pest_control/
│   ├── processed_data/
│   └── data_ingestion.py            # Script to populate ChromaDB
│
├── logs/                            # Centralized logging
│   ├── agents/                      # Per-agent logs (JSON)
│   ├── errors/                      # Error logs
│   └── sessions/                    # Session-based logs
│
├── config/                          # Configuration files
│   ├── __init__.py
│   ├── settings.py                  # Centralized config
│   ├── api_keys.py                  # API key management
│   └── agent_configs.yaml           # Agent-specific configs
│
├── tests/                           # Unit and integration tests
│   ├── test_adk_agents.py
│   ├── test_langchain_agents.py
│   └── test_a2a_communication.py
│
├── scripts/                         # Utility scripts
│   ├── setup_vectordb.py            # Initialize ChromaDB
│   ├── start_mcp_servers.py         # Start all MCP servers
│   ├── start_langchain_a2a.py       # Start LangChain A2A servers
│   └── populate_sample_data.py      # Add sample agricultural data
│
├── .env                             # Environment variables
├── .gitignore
├── requirements.txt                 # All dependencies
├── README.md                        # Setup and usage instructions
└── initial_plan.md                  # This document

```

---

## 5. Agent Role Specifications

### 5.1 ADK Agents

#### **Orchestrator Agent** (Root Agent)
- **Role**: Main entry point, workflow orchestration
- **Tools**: A2A clients for LangChain agents
- **State Management**: Maintains global state across all agents
- **Callbacks**: Tracks overall workflow progress

#### **Planner Agent**
- **Role**: Query decomposition and task planning
- **Input**: Farmer query (English/Hindi)
- **Output**: Execution plan with agent sequence
- **Prompt Engineering**: Role-specific prompts for agricultural planning

#### **Weather Agent**
- **Role**: Real-time weather data retrieval
- **Tools**: Weather MCP server (OpenWeatherMap)
- **Output**: Temperature, rainfall, humidity, forecast
- **Parallel Execution**: Runs alongside RAG Researcher

#### **Pest & Disease Identifier Agent**
- **Role**: Identify pests/diseases and suggest treatments
- **Tools**: RAG retrieval (via A2A), validation tools
- **Knowledge Base**: Pest control database
- **Output**: Pest name, symptoms, treatment methods

#### **Fertilizer Recommendation Agent**
- **Role**: Fertilizer recommendations based on soil and crop
- **Tools**: Soil Data MCP server
- **Output**: Fertilizer type, dosage, timing, cost

#### **Validator Agent**
- **Role**: Hallucination prevention and fact-checking
- **Methods**: 
  - Cross-reference with trusted sources
  - Consistency checking across agent outputs
  - Confidence scoring (0.0 - 1.0)
- **Threshold**: Reject outputs below 0.7 confidence

### 5.2 LangChain Agents (with A2A Server)

#### **RAG Researcher Agent**
- **Role**: Retrieve relevant agricultural knowledge
- **Vector Store**: ChromaDB with semantic search
- **Data Sources**: Government schemes, crop advisories, fertilizers
- **A2A Endpoint**: `http://localhost:8001/invoke`
- **Parallel Execution**: Runs alongside Weather Agent

#### **Translation Agent**
- **Role**: English ↔ Hindi translation
- **Models**: 
  - `Helsinki-NLP/opus-mt-en-hi`
  - `Helsinki-NLP/opus-mt-hi-en`
- **A2A Endpoint**: `http://localhost:8002/invoke`
- **Output**: Bilingual responses

#### **Market Price Analyzer Agent**
- **Role**: Crop price analysis and market trends
- **Data Sources**: 
  - data.gov.in agricultural APIs
  - Market scraping (if needed)
- **A2A Endpoint**: `http://localhost:8003/invoke`
- **Output**: Current prices, trends, selling recommendations

---

## 6. Structured Output Format

### 6.1 Final Response Schema (Pydantic Model)

```python
class AgriAssistResponse(BaseModel):
    session_id: str
    timestamp: datetime
    farmer_query: Dict[str, str]  # {"english": "...", "hindi": "..."}
    
    recommendations: Dict[str, Any] = {
        "weather": {
            "data": {...},
            "source": "OpenWeatherMap",
            "confidence": 0.95
        },
        "pest_disease": {
            "identified": "...",
            "treatment": "...",
            "confidence": 0.88
        },
        "fertilizer": {
            "recommended": "...",
            "dosage": "...",
            "confidence": 0.92
        },
        "market_price": {
            "current_price": "...",
            "trend": "...",
            "confidence": 0.85
        }
    }
    
    validation_status: str  # "PASSED" / "NEEDS_REVIEW"
    overall_confidence: float
    
    sources: List[Dict[str, str]]  # Citation sources
    
    output: Dict[str, str] = {
        "english": "Detailed recommendations in English...",
        "hindi": "हिंदी में विस्तृत सिफारिशें..."
    }
    
    metadata: Dict[str, Any] = {
        "total_execution_time_ms": 1234,
        "agents_invoked": [...],
        "parallel_steps": 1,
        "sequential_steps": 5
    }
```

### 6.2 Output Formats Supported
1. **JSON**: Structured API response
2. **Markdown**: Human-readable report
3. **Table**: Tabular data for specific queries

---

## 7. External APIs & Data Sources

### 7.1 Free/Open-Source APIs

| Service | API | Purpose | Rate Limit |
|---------|-----|---------|------------|
| OpenWeatherMap | Free tier | Weather data | 60 calls/min |
| ISRIC SoilGrids | Open API | Soil data | Unlimited |
| data.gov.in | Agricultural APIs | Crop prices | Varies |
| Government Portals | Web scraping | Schemes, advisories | N/A |

### 7.2 Web Scraping Targets
- **agricoop.gov.in**: Government schemes
- **pmkisan.gov.in**: PM-KISAN scheme details
- **ICAR websites**: Agricultural advisories
- **State agriculture dept websites**: Localized information

---

## 8. Monitoring, Logging & Observability

### 8.1 Callback-Based Logging

**Custom Callbacks** (not Python logging):
```python
class AgriAssistCallback(BaseCallbackHandler):
    """Custom callback for JSON time-series logging"""
    
    def on_agent_start(self, agent_name, input_data):
        # Log to JSON with timestamp
        
    def on_tool_call(self, tool_name, input, output):
        # Track tool usage
        
    def on_llm_call(self, prompt, response, latency):
        # Track LLM calls and latency
        
    def on_validation(self, result, confidence):
        # Track validation results
        
    def on_agent_end(self, agent_name, output_data):
        # Final output logging
```

**LangSmith Integration**:
- Enabled via environment variables
- Tracks all LangChain agent calls
- Provides trace visualization
- Project: `pr-diligent-ritual-45`

### 8.2 Real-Time JSON Logs

**Log Format** (Time-Series):
```json
[
  {
    "timestamp": "2025-11-18T10:30:45.123Z",
    "event_id": "evt_001",
    "session_id": "session_abc123",
    "agent": "orchestrator",
    "event_type": "workflow_start",
    "data": {"query": "..."}
  },
  {
    "timestamp": "2025-11-18T10:30:45.456Z",
    "event_id": "evt_002",
    "session_id": "session_abc123",
    "agent": "weather_agent",
    "event_type": "parallel_execution_start",
    "data": {...}
  }
]
```

**Storage**: Rotating JSON files in `logs/sessions/` directory

---

## 9. Hallucination Mitigation Strategy

### 9.1 Validator Agent Techniques

1. **Cross-Validation**: 
   - Compare outputs from multiple agents
   - Check for contradictions

2. **Source Verification**:
   - Verify against RAG retrieved documents
   - Check API responses for consistency

3. **Confidence Scoring**:
   - Each agent provides confidence score
   - Validator aggregates and adjusts scores
   - Threshold: 0.7 (configurable)

4. **Fact-Checking**:
   - Critical facts checked against trusted sources
   - Government data takes precedence

5. **Consistency Checking**:
   - Ensure recommendations align with query context
   - Check for logical inconsistencies

### 9.2 RAG-Based Grounding
- All recommendations grounded in retrieved documents
- Source citations provided for transparency
- No hallucinated facts in final output

---

## 10. Setup & Deployment Instructions

### 10.1 Virtual Environment Setup
```bash
# Create virtual environment (Python 3.13.5)
python -m venv .venv

# Activate (Windows PowerShell)
.venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt
```

### 10.2 Initial Setup
```bash
# 1. Populate ChromaDB with sample data
python scripts/populate_sample_data.py

# 2. Start MCP servers (separate terminals)
python scripts/start_mcp_servers.py

# 3. Start LangChain A2A servers (separate terminals)
python scripts/start_langchain_a2a.py

# 4. Run ADK agents
cd adk_agents
adk web
```

### 10.3 ADK Web UI Access
- URL: `http://localhost:8000`
- Select agent: `orchestrator` (root agent)
- Interact via chat interface

---

## 11. Key Requirements Compliance

✅ **6+ Agents**: 6 ADK + 3 LangChain = 9 agents total  
✅ **Role Specialization**: Each agent has distinct role  
✅ **Sequential Execution**: Planner → Pest → Fertilizer → Validator → Output  
✅ **Parallel Execution**: Weather Agent || RAG Researcher  
✅ **Prompt Design**: Role-specific prompts for each agent  
✅ **Context Sharing**: State object passed between agents  
✅ **Tool Integration (MCP)**: 3 MCP servers + multiple tools  
✅ **Structured Output**: Pydantic models, JSON/Markdown  
✅ **Memory**: State management in ADK, ConversationMemory in LangChain  
✅ **Hallucination Mitigation**: Validator agent with confidence scoring  
✅ **Logging via Callbacks**: Custom JSON callbacks + LangSmith  
✅ **A2A Protocol**: LangChain agents communicate with ADK via A2A  
✅ **ADK/LangChain Interoperability**: Hybrid architecture  

---

## 12. Next Steps

1. ✅ Complete architecture documented
2. 🔄 Create folder structure
3. 🔄 Implement ADK agents
4. 🔄 Implement LangChain agents with A2A
5. 🔄 Setup MCP servers
6. 🔄 Configure logging and callbacks
7. 🔄 Populate RAG data
8. 🔄 Testing and validation
9. 🔄 Documentation and README

---

**Document Version**: 1.0  
**Last Updated**: November 18, 2025  
**Author**: Senior AI Engineer (200 IQ 🧠)  
**Status**: Architecture Finalized ✅