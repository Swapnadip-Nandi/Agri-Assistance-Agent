# AgriAssist Application Startup Script
# This script starts all required services for the AgriAssist application

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Starting AgriAssist Application" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Activate virtual environment
Write-Host "✓ Activating virtual environment..." -ForegroundColor Green
& ".\.venv\Scripts\Activate.ps1"

# Start LangChain A2A Servers (in background)
Write-Host "✓ Starting LangChain A2A servers..." -ForegroundColor Green
Start-Process -FilePath "python" -ArgumentList "scripts\start_langchain_a2a.py" -WindowStyle Minimized -WorkingDirectory $PWD

# Wait for A2A servers to start
Write-Host "  Waiting 5 seconds for A2A servers to initialize..." -ForegroundColor Yellow
Start-Sleep -Seconds 5

# Start ADK Web Interface
Write-Host "✓ Starting ADK Web Interface..." -ForegroundColor Green
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Application Started Successfully!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Services Running:" -ForegroundColor Yellow
Write-Host "  • RAG Agent:         http://localhost:8001" -ForegroundColor White
Write-Host "  • Translation Agent: http://localhost:8002" -ForegroundColor White
Write-Host "  • Market Price Agent: http://localhost:8003" -ForegroundColor White
Write-Host "  • ADK Web UI:        http://127.0.0.1:8000" -ForegroundColor White
Write-Host ""
Write-Host "Press Ctrl+C to stop all services" -ForegroundColor Yellow
Write-Host ""

# Start ADK (this will block until stopped)
& ".\.venv\Scripts\adk.exe" web adk_agents --port 8000
