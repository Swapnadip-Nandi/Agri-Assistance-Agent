# AgriAssist - Setup and Execution Guide

## Quick Setup (Step-by-Step)

### 1. Open PowerShell and Navigate to Project

```powershell
cd "D:\Practice Lab-AI-Agent\Agri-Assist Draft-3"
```

### 2. Create and Activate Virtual Environment

```powershell
# Create virtual environment
python -m venv .venv

# Activate (Windows PowerShell)
.\.venv\Scripts\Activate.ps1

# Verify Python version
python --version
# Should show: Python 3.13.5
```

### 3. Install Dependencies

```powershell
# Upgrade pip first
python -m pip install --upgrade pip

# Install all requirements (may take 5-10 minutes)
pip install -r requirements.txt
```

**Expected packages** (~50 packages):
- google-adk
- langchain, langchain-google-genai
- chromadb
- fastapi, uvicorn
- transformers, torch
- And more...

### 4. Verify Installation

```powershell
# Check ADK installation
python -c "import google.adk; print('ADK installed')"

# Check LangChain
python -c "import langchain; print('LangChain installed')"

# Check ChromaDB
python -c "import chromadb; print('ChromaDB installed')"
```

### 5. Initialize ChromaDB with Sample Data

```powershell
python scripts\populate_sample_data.py
```

**Expected output**:
```
Initializing ChromaDB and embeddings...
Created 15 documents
Split into XX chunks
Creating vector store in ChromaDB...
✓ Successfully populated ChromaDB with XX chunks!
✓ Persisted to: .\data\chroma_db
```

### 6. Start LangChain A2A Servers

**Open NEW PowerShell terminal** (keep first one open):

```powershell
cd "D:\Practice Lab-AI-Agent\Agri-Assist Draft-3"
.\.venv\Scripts\Activate.ps1

python scripts\start_langchain_a2a.py
```

**Expected output**:
```
============================================================
AgriAssist - Starting LangChain A2A Servers
============================================================

============================================================
Starting RAG Researcher Agent on port 8001...
============================================================
Loading translation models...
Translation models loaded successfully!
✓ RAG Researcher Agent started

============================================================
Starting Translation Agent on port 8002...
============================================================
✓ Translation Agent started

============================================================
Starting Market Price Analyzer Agent on port 8003...
============================================================
✓ Market Price Analyzer Agent started

All A2A Servers Started!
```

**Keep this terminal running!**

### 7. Start ADK Agents

**Open ANOTHER PowerShell terminal**:

```powershell
cd "D:\Practice Lab-AI-Agent\Agri-Assist Draft-3"
.\.venv\Scripts\Activate.ps1

cd adk_agents
adk web
```

**Expected output**:
```
INFO:     Started server process
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8080
```

### 8. Access ADK Dev UI

Open browser: **http://localhost:8000** or **http://localhost:8080**

**UI Features**:
- Agent dropdown (select "orchestrator")
- Chat interface
- Event logs viewer
- Function call inspector
- Audio input (if using Live API models)

---

## Testing the System

### Test 1: Simple Weather Query

**Query**: 
```
What is the weather in Delhi?
```

**Expected Response**:
- Weather data (temperature, humidity, etc.)
- Source: OpenWeatherMap
- Confidence score

### Test 2: Pest Identification

**Query**:
```
My rice crop has dead hearts and bore holes in stems. What is the problem?
```

**Expected Response**:
- Pest: Stem Borer
- Organic control methods
- Chemical control options
- Prevention strategies

### Test 3: RAG Query (Government Scheme)

**Query**:
```
Tell me about PM-KISAN scheme
```

**Expected Response**:
- Scheme details from RAG
- Eligibility criteria
- Payment structure
- Source citation

### Test 4: Complex Query (Parallel + Sequential + Translation)

**Query**:
```
I am growing wheat in Punjab on 2 hectares. My soil pH is 6.5 and phosphorus is low. Tell me the weather, recommend fertilizers, and give market prices. Provide in Hindi.
```

**Expected Workflow**:
1. Planner decomposes query
2. Parallel: Weather agent + RAG agent
3. Sequential: Fertilizer agent → Market price agent → Validator
4. Translation to Hindi
5. Structured output (JSON + Markdown)

---

## Monitoring & Debugging

### View Session Logs

```powershell
# Latest session log
ls logs\sessions\

# View specific session
cat logs\sessions\session_<id>.json | ConvertFrom-Json | ConvertTo-Json -Depth 10
```

### View Agent Logs

```powershell
# View specific agent log
cat logs\agents\orchestrator_20251118.json | ConvertFrom-Json | ConvertTo-Json -Depth 10
```

### Check A2A Server Health

```powershell
# RAG Agent
curl http://localhost:8001/health

# Translation Agent
curl http://localhost:8002/health

# Market Price Agent
curl http://localhost:8003/health
```

---

## Troubleshooting

### Issue: `adk web` fails

**Error**: `adk: command not found`

**Solution**:
```powershell
pip install --upgrade google-adk
```

### Issue: Import errors for google.adk

**Cause**: Packages not installed yet

**Solution**:
```powershell
pip install -r requirements.txt
```

### Issue: ChromaDB empty

**Error**: "No documents found in vector store"

**Solution**:
```powershell
python scripts\populate_sample_data.py
```

### Issue: A2A servers not responding

**Check if servers are running**:
```powershell
netstat -an | findstr "8001 8002 8003"
```

**Restart servers**:
```powershell
# Stop (Ctrl+C in server terminal)
# Restart
python scripts\start_langchain_a2a.py
```

### Issue: Translation models downloading

**First run**: Helsinki-NLP models (~600MB total) download automatically. Wait patiently.

**Check download location**:
```
C:\Users\<YourUser>\.cache\huggingface\hub\
```

---

## Architecture Verification

### Verify Agent Count (9 total)

**ADK Agents (6)**:
```
adk_agents/
├── orchestrator/
├── planner/
├── weather/
├── pest_disease/
├── fertilizer/
└── validator/
```

**LangChain Agents (3)**:
```
langchain_agents/
├── rag_researcher/    (A2A: 8001)
├── translation/       (A2A: 8002)
└── market_price/      (A2A: 8003)
```

### Verify Parallel Execution

Check logs for simultaneous execution:
```json
{
  "event_type": "parallel_execution_start",
  "agents": ["weather_agent", "rag_researcher"]
}
```

### Verify A2A Communication

Check orchestrator logs for A2A calls:
```json
{
  "tool_name": "call_rag_agent_a2a",
  "status": "success"
}
```

---

## Next Steps

1. **Add OpenWeatherMap API Key** (for real weather data):
   - Get free key: https://openweathermap.org/api
   - Add to `.env`: `OPENWEATHER_API_KEY=your_key`

2. **Customize Agricultural Data**:
   - Add documents to `data/raw_data/`
   - Re-run: `python scripts\populate_sample_data.py`

3. **Deploy to Production**:
   - See `initial_plan.md` for deployment strategies
   - Cloud Run, GKE, or Agent Engine

---

## Stopping the System

1. **Stop ADK**: Press `Ctrl+C` in ADK terminal
2. **Stop A2A Servers**: Press `Ctrl+C` in A2A server terminal
3. **Deactivate venv**: Type `deactivate`

---

**System Status Check**:
```powershell
# Check all running processes
Get-Process python
```

**Happy Farming! 🌾🚜**
