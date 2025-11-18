# 🚀 Quick Start - AgriAssist Multi-Agent System

## ⚡ 5-Minute Setup

### Prerequisites Check
```powershell
# Verify Python version
python --version
# Should show: Python 3.13.5 (or 3.9+)
```

---

## 📋 Step-by-Step Execution

### 1️⃣ Open PowerShell as Administrator

```powershell
# Navigate to project
cd "D:\Practice Lab-AI-Agent\Agri-Assist Draft-3"
```

### 2️⃣ Create Virtual Environment (First Time Only)

```powershell
# Create venv
python -m venv .venv

# Activate venv
.\.venv\Scripts\Activate.ps1

# If you get execution policy error, run:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### 3️⃣ Install Dependencies (First Time Only)

```powershell
# Upgrade pip
python -m pip install --upgrade pip

# Install all packages (takes 5-10 min)
pip install -r requirements.txt

# Verify installation
python -c "import google.adk; import langchain; import chromadb; print('✓ All packages installed!')"
```

### 4️⃣ Initialize Vector Database (First Time Only)

```powershell
# Populate ChromaDB with agricultural data
python scripts\populate_sample_data.py
```

**Expected output**:
```
✓ Successfully populated ChromaDB with XX chunks!
✓ Persisted to: .\data\chroma_db
✓ Vector database ready for use!
```

---

## 🎮 Running the System (Every Time)

### Terminal 1: Start A2A Servers

```powershell
cd "D:\Practice Lab-AI-Agent\Agri-Assist Draft-3"
.\.venv\Scripts\Activate.ps1

python scripts\start_langchain_a2a.py
```

**Wait until you see**:
```
All A2A Servers Started!

Servers running:
  1. RAG Researcher Agent: http://localhost:8001
  2. Translation Agent: http://localhost:8002
  3. Market Price Analyzer Agent: http://localhost:8003

Press Ctrl+C to stop all servers...
```

**✅ Keep this terminal running!**

---

### Terminal 2: Start ADK Agents

**Open NEW PowerShell window**:

```powershell
cd "D:\Practice Lab-AI-Agent\Agri-Assist Draft-3"
.\.venv\Scripts\Activate.ps1

cd adk_agents
adk web
```

**Wait until you see**:
```
INFO:     Uvicorn running on http://0.0.0.0:8080
```

**✅ Keep this terminal running!**

---

### Browser: Open ADK Dev UI

Open browser and go to:
- **http://localhost:8000** OR
- **http://localhost:8080**

---

## 🎯 Test Queries

### Query 1: Weather (Simple)
```
What is the weather in Mumbai?
```

### Query 2: Pest Identification
```
My rice crop has dead hearts and white ear heads. What pest is this and how do I treat it?
```

### Query 3: Fertilizer Recommendation
```
I am growing wheat on 2 hectares. My soil pH is 6.5 and phosphorus is low. What fertilizer should I use?
```

### Query 4: Government Scheme
```
Tell me about PM-KISAN scheme
```

### Query 5: Complex Query (Triggers Parallel Execution)
```
I am growing cotton in Gujarat. Tell me the weather forecast, identify any pest problems, recommend fertilizers, and give current market prices. Provide answer in Hindi.
```

### Query 6: Market Price
```
What is the current market price of rice? Should I sell now or wait?
```

---

## 📊 Verify System is Working

### Check A2A Server Health

**Open NEW PowerShell** (with venv activated):

```powershell
# Check RAG Agent
curl http://localhost:8001/health

# Check Translation Agent
curl http://localhost:8002/health

# Check Market Price Agent
curl http://localhost:8003/health
```

**Expected**: `{"status":"healthy","agent":"..."}`

---

## 🔍 View Logs

### View Latest Session Log

```powershell
# List all sessions
ls logs\sessions\

# View latest session (replace <id> with actual session ID)
cat logs\sessions\session_<id>.json
```

### View Agent-Specific Logs

```powershell
# List agent logs
ls logs\agents\

# View orchestrator log (today's date)
cat logs\agents\orchestrator_20251118.json
```

---

## 🛑 Stopping the System

### Stop Gracefully

1. **In Terminal 2 (ADK)**: Press `Ctrl+C`
2. **In Terminal 1 (A2A)**: Press `Ctrl+C`
3. **Deactivate venv**: Type `deactivate` in each terminal

---

## 🔧 Common Issues & Quick Fixes

### Issue: "adk: command not found"
```powershell
pip install --upgrade google-adk
```

### Issue: "Module 'google.adk' not found"
```powershell
pip install -r requirements.txt
```

### Issue: "ChromaDB collection not found"
```powershell
python scripts\populate_sample_data.py
```

### Issue: "Connection refused to localhost:8001/8002/8003"
**Solution**: A2A servers not running. Start them in Terminal 1.

### Issue: "Translation models downloading slowly"
**Expected**: First run downloads ~600MB. Be patient (5-10 min).

### Issue: PowerShell execution policy error
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

---

## 📸 What to Expect in ADK UI

### Main Interface
- **Agent Dropdown**: Select "orchestrator"
- **Chat Box**: Enter your agricultural query
- **Events Tab**: View agent execution flow
- **Trace Button**: See function calls and latencies

### Workflow Visualization

You'll see events like:
```
1. orchestrator_agent: Agent started
2. planner_agent: Creating execution plan
3. [PARALLEL] weather_agent + rag_researcher_agent
4. pest_disease_agent: Identifying pest
5. fertilizer_agent: Recommending fertilizer
6. validator_agent: Cross-validating outputs
7. translation_agent: Translating to Hindi
8. orchestrator_agent: Formatting output
```

---

## 🎓 Understanding the Output

### Structured Response Format

```json
{
  "session_id": "abc123",
  "timestamp": "2025-11-18T10:30:45Z",
  "farmer_query": {
    "english": "...",
    "hindi": "..."
  },
  "recommendations": {
    "weather": {...},
    "pest_disease": {...},
    "fertilizer": {...},
    "market_price": {...}
  },
  "validation_status": "PASSED",
  "overall_confidence": 0.87,
  "sources": [...]
}
```

### Confidence Scores
- **≥ 0.85**: High confidence, reliable ✅
- **0.70-0.84**: Acceptable, review recommended ⚠️
- **< 0.70**: Low confidence, consult expert ⛔

---

## 🎉 Success Indicators

### ✅ System Working Correctly When:

1. **Terminal 1** shows: "All A2A Servers Started!"
2. **Terminal 2** shows: "Uvicorn running on http://..."
3. **Browser** loads ADK Dev UI at localhost:8000
4. **Health checks** return `{"status":"healthy"}`
5. **Test query** returns structured response
6. **Logs** appear in `logs/sessions/` directory
7. **LangSmith** shows traces (if enabled)

---

## 📚 Additional Resources

### Documentation Files
- **README.md**: Comprehensive project overview
- **SETUP_GUIDE.md**: Detailed setup instructions
- **IMPLEMENTATION_SUMMARY.md**: Technical deep dive
- **initial_plan.md**: Architecture documentation

### Key Directories
- `adk_agents/`: ADK agent implementations
- `langchain_agents/`: LangChain A2A agents
- `tools/callbacks/`: JSON logging system
- `config/`: Configuration settings
- `logs/`: Real-time JSON logs
- `data/chroma_db/`: Vector database

---

## 🚀 Production Deployment (Future)

### Cloud Run Deployment
```bash
gcloud run deploy agriassist \
  --source . \
  --region asia-south1 \
  --allow-unauthenticated
```

### Environment Variables for Production
```env
GOOGLE_API_KEY=<production_key>
OPENWEATHER_API_KEY=<your_key>
LANGSMITH_TRACING=true
```

---

## 🎯 Project Statistics

- **Total Agents**: 9 (6 ADK + 3 LangChain)
- **Lines of Code**: 2,500+
- **API Integrations**: 3 (Weather, Soil, Market)
- **Languages Supported**: 2 (English, Hindi)
- **Vector DB Documents**: 15+
- **Response Time**: 7-10 seconds
- **Confidence Threshold**: 0.7

---

## 🏆 System Capabilities

### ✅ What AgriAssist Can Do:
- Provide weather forecasts for any Indian location
- Identify crop pests and diseases with treatments
- Recommend fertilizers based on soil and crop
- Analyze market prices and suggest selling times
- Explain government schemes in simple language
- Translate all advice to Hindi
- Validate outputs to prevent hallucinations
- Maintain conversation context across queries
- Log all interactions in JSON format
- Provide confidence scores for reliability

---

## 💡 Pro Tips

### Maximize Performance
1. **Keep both terminals running** (don't close them)
2. **Use specific queries** for better results
3. **Check confidence scores** before acting on advice
4. **View logs** to debug issues
5. **Monitor LangSmith** for traces (if enabled)

### Best Practices
- Start with simple queries to test
- Gradually try complex queries
- Check all 3 A2A servers are healthy
- Review validation scores
- Consult experts for low-confidence results

---

## 📞 Need Help?

### Quick Diagnostics
```powershell
# Check running Python processes
Get-Process python

# Check ports in use
netstat -an | findstr "8000 8001 8002 8003 8080"

# Check venv activation
python -c "import sys; print(sys.prefix)"
```

### Reset Everything
```powershell
# Stop all Python processes
Get-Process python | Stop-Process -Force

# Restart from Step 4 (Running the System)
```

---

## ✨ You're All Set!

**System Status**: ✅ Ready to help farmers!

**Start asking agricultural questions and watch the multi-agent system in action!** 🌾🚜

---

**Built with ❤️ for Indian Farmers**  
**November 2025 | Senior AI Engineer**
