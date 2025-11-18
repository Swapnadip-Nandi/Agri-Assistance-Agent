# AgriAssist - How to Run

## ✅ Prerequisites (Already Completed)
- ✓ Virtual environment created
- ✓ Dependencies installed
- ✓ ChromaDB populated
- ✓ Configuration files ready

## 🚀 Quick Start

### Option 1: Using Startup Script (Recommended)
```powershell
.\start_app.ps1
```

### Option 2: Manual Startup

**Step 1: Activate Virtual Environment**
```powershell
.\.venv\Scripts\Activate.ps1
```

**Step 2: Start LangChain A2A Servers**
```powershell
# In a new terminal
python scripts\start_langchain_a2a.py
```

**Step 3: Start ADK Web Interface**
```powershell
# In another terminal (with venv activated)
.\.venv\Scripts\adk.exe web adk_agents --port 8000
```

**Step 4: Access the Application**
- Open browser: http://127.0.0.1:8000

## 📊 Services & Ports

| Service | Port | URL |
|---------|------|-----|
| RAG Agent | 8001 | http://localhost:8001 |
| Translation Agent | 8002 | http://localhost:8002 |
| Market Price Agent | 8003 | http://localhost:8003 |
| ADK Web UI | 8000 | http://127.0.0.1:8000 |

## 🎯 Testing the Application

1. Open http://127.0.0.1:8000 in your browser
2. Select an agent from the sidebar (fertilizer, weather, pest_disease, etc.)
3. Submit agricultural queries like:
   - "Recommend fertilizers for wheat cultivation"
   - "Identify pest problems in rice crops"
   - "Weather forecast for farming"
   - "Current market prices for crops"

## 🛑 Stopping the Application

Press `Ctrl+C` in the terminals where services are running.

Or kill all processes:
```powershell
Get-Process | Where-Object {$_.ProcessName -like "*adk*" -or $_.ProcessName -like "*python*"} | Stop-Process -Force
```

## ⚠️ Troubleshooting

**Issue: Port already in use**
```powershell
# Check what's using the port
netstat -ano | findstr ":8000"
# Kill the process
taskkill /PID <PID> /F
```

**Issue: Agent not loading**
- Make sure all files in `adk_agents/` have `root_agent` variable
- Check `.env` file has `GEMINI_MODEL=gemini-1.5-flash-002`

**Issue: ChromaDB errors**
```powershell
# Rebuild the database
Remove-Item -Recurse -Force data\chroma_db
python scripts\populate_sample_data.py
```

## 📝 Configuration

Edit `.env` file to change:
- `GOOGLE_API_KEY`: Your Gemini API key
- `GEMINI_MODEL`: AI model (gemini-1.5-flash-002)
- `OPENWEATHER_API_KEY`: Weather API key (optional)

## 🌾 Happy Farming with AgriAssist!
