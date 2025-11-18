"""
Start all LangChain A2A servers
"""
import subprocess
import sys
import time
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


def start_server(server_name: str, script_path: str, port: int):
    """Start a single A2A server"""
    print(f"\n{'='*60}")
    print(f"Starting {server_name} on port {port}...")
    print(f"{'='*60}")
    
    try:
        # Start server in new process
        process = subprocess.Popen(
            [sys.executable, script_path],
            cwd=str(project_root)
        )
        
        print(f"✓ {server_name} started (PID: {process.pid})")
        print(f"  Health check: http://localhost:{port}/health")
        print(f"  Invoke endpoint: http://localhost:{port}/invoke")
        
        return process
    except Exception as e:
        print(f"✗ Failed to start {server_name}: {str(e)}")
        return None


def main():
    """Start all A2A servers"""
    print("\n" + "="*60)
    print("AgriAssist - Starting LangChain A2A Servers")
    print("="*60)
    
    servers = [
        {
            "name": "RAG Researcher Agent",
            "script": "langchain_agents/rag_researcher/agent.py",
            "port": 8001
        },
        {
            "name": "Translation Agent",
            "script": "langchain_agents/translation/agent.py",
            "port": 8002
        },
        {
            "name": "Market Price Analyzer Agent",
            "script": "langchain_agents/market_price/agent.py",
            "port": 8003
        }
    ]
    
    processes = []
    
    for server in servers:
        script_path = project_root / server["script"]
        process = start_server(server["name"], str(script_path), server["port"])
        if process:
            processes.append(process)
        time.sleep(2)  # Wait between starts
    
    print("\n" + "="*60)
    print("All A2A Servers Started!")
    print("="*60)
    print("\nServers running:")
    for i, server in enumerate(servers, 1):
        if i <= len(processes):
            print(f"  {i}. {server['name']}: http://localhost:{server['port']}")
    
    print("\nPress Ctrl+C to stop all servers...")
    
    try:
        # Wait for keyboard interrupt
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\nStopping all servers...")
        for process in processes:
            process.terminate()
            process.wait()
        print("✓ All servers stopped")


if __name__ == "__main__":
    main()
