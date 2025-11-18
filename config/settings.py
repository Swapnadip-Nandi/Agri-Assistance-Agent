"""
Centralized Configuration Management for AgriAssist
"""
import os
from pathlib import Path
from typing import Dict, Any
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Project root directory
PROJECT_ROOT = Path(__file__).parent.parent.absolute()


class Settings(BaseSettings):
    """Application settings from environment variables"""
    
    # Google Gemini Configuration
    google_api_key: str = os.getenv("GOOGLE_API_KEY", "")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    google_genai_use_vertexai: bool = os.getenv("GOOGLE_GENAI_USE_VERTEXAI", "FALSE") == "TRUE"
    
    # LangSmith Configuration
    langsmith_tracing: bool = os.getenv("LANGSMITH_TRACING", "true").lower() == "true"
    langsmith_endpoint: str = os.getenv("LANGSMITH_ENDPOINT", "https://api.smith.langchain.com")
    langsmith_api_key: str = os.getenv("LANGSMITH_API_KEY", "")
    langsmith_project: str = os.getenv("LANGSMITH_PROJECT", "agriassist")
    
    # Tavily API
    tavily_api_key: str = os.getenv("TAVILY_API_KEY", "")
    
    # Vector Store Configuration
    chroma_persist_dir: Path = PROJECT_ROOT / os.getenv("CHROMA_PERSIST_DIR", "data/chroma_db")
    embedding_model: str = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    
    # Output Storage Configuration
    outputs_dir: Path = PROJECT_ROOT / os.getenv("OUTPUTS_DIR", "data/outputs")
    
    # Translation Models
    translation_model_en_hi: str = os.getenv("TRANSLATION_MODEL_EN_HI", "Helsinki-NLP/opus-mt-en-hi")
    translation_model_hi_en: str = os.getenv("TRANSLATION_MODEL_HI_EN", "Helsinki-NLP/opus-mt-hi-en")
    
    # Logging Configuration
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    log_dir: Path = PROJECT_ROOT / os.getenv("LOG_DIR", "logs")
    enable_console_logging: bool = os.getenv("ENABLE_CONSOLE_LOGGING", "true").lower() == "true"
    enable_file_logging: bool = os.getenv("ENABLE_FILE_LOGGING", "true").lower() == "true"
    
    # Agent Configuration
    max_retries: int = int(os.getenv("MAX_RETRIES", "3"))
    agent_timeout: int = int(os.getenv("AGENT_TIMEOUT", "60"))
    confidence_threshold: float = float(os.getenv("CONFIDENCE_THRESHOLD", "0.7"))
    
    # ADK Configuration
    adk_host: str = os.getenv("ADK_HOST", "0.0.0.0")
    adk_port: int = int(os.getenv("ADK_PORT", "8080"))
    adk_reload: bool = os.getenv("ADK_RELOAD", "true").lower() == "true"
    
    # A2A Protocol Endpoints
    rag_agent_a2a_url: str = os.getenv("RAG_AGENT_A2A_URL", "http://localhost:8001")
    translation_agent_a2a_url: str = os.getenv("TRANSLATION_AGENT_A2A_URL", "http://localhost:8002")
    market_price_agent_a2a_url: str = os.getenv("MARKET_PRICE_AGENT_A2A_URL", "http://localhost:8003")
    
    # External APIs
    openweather_api_key: str = os.getenv("OPENWEATHER_API_KEY", "")
    openweather_base_url: str = os.getenv("OPENWEATHER_BASE_URL", "https://api.openweathermap.org/data/2.5")
    soilgrids_api_url: str = os.getenv("SOILGRIDS_API_URL", "https://rest.isric.org/soilgrids/v2.0")
    data_gov_in_api_key: str = os.getenv("DATA_GOV_IN_API_KEY", "")
    
    # MCP Server Ports
    mcp_weather_server_port: int = int(os.getenv("MCP_WEATHER_SERVER_PORT", "9001"))
    mcp_soil_server_port: int = int(os.getenv("MCP_SOIL_SERVER_PORT", "9002"))
    mcp_scraper_server_port: int = int(os.getenv("MCP_SCRAPER_SERVER_PORT", "9003"))
    
    # Web Scraping
    scraping_user_agent: str = os.getenv("SCRAPING_USER_AGENT", "Mozilla/5.0")
    scraping_timeout: int = int(os.getenv("SCRAPING_TIMEOUT", "30"))
    scraping_max_retries: int = int(os.getenv("SCRAPING_MAX_RETRIES", "3"))
    
    # Government Portal URLs
    gov_agricoop_url: str = os.getenv("GOV_AGRICOOP_URL", "https://agricoop.gov.in")
    gov_pmkisan_url: str = os.getenv("GOV_PMKISAN_URL", "https://pmkisan.gov.in")
    gov_icar_url: str = os.getenv("GOV_ICAR_URL", "https://icar.org.in")
    
    # Session Management
    session_timeout: int = int(os.getenv("SESSION_TIMEOUT", "3600"))
    max_conversation_history: int = int(os.getenv("MAX_CONVERSATION_HISTORY", "10"))
    
    # Development Settings
    debug_mode: bool = os.getenv("DEBUG_MODE", "true").lower() == "true"
    verbose_logging: bool = os.getenv("VERBOSE_LOGGING", "true").lower() == "true"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()


# Agent-specific configurations
AGENT_CONFIGS: Dict[str, Dict[str, Any]] = {
    "orchestrator": {
        "name": "orchestrator_agent",
        "description": "Main orchestrator for AgriAssist multi-agent system",
        "model": settings.gemini_model,
        "temperature": 0.3,
        "max_tokens": 2048,
    },
    "planner": {
        "name": "planner_agent",
        "description": "Plans and decomposes farmer queries into subtasks",
        "model": settings.gemini_model,
        "temperature": 0.2,
        "max_tokens": 1024,
    },
    "weather": {
        "name": "weather_agent",
        "description": "Provides weather information for agricultural planning",
        "model": settings.gemini_model,
        "temperature": 0.1,
        "max_tokens": 1024,
    },
    "pest_disease": {
        "name": "pest_disease_agent",
        "description": "Identifies pests and diseases, suggests treatments",
        "model": settings.gemini_model,
        "temperature": 0.2,
        "max_tokens": 1536,
    },
    "fertilizer": {
        "name": "fertilizer_agent",
        "description": "Recommends fertilizers based on soil and crop data",
        "model": settings.gemini_model,
        "temperature": 0.2,
        "max_tokens": 1536,
    },
    "validator": {
        "name": "validator_agent",
        "description": "Validates outputs and prevents hallucinations",
        "model": settings.gemini_model,
        "temperature": 0.1,
        "max_tokens": 2048,
    },
}

# Ensure required directories exist
settings.chroma_persist_dir.mkdir(parents=True, exist_ok=True)
settings.outputs_dir.mkdir(parents=True, exist_ok=True)
settings.log_dir.mkdir(parents=True, exist_ok=True)
(settings.log_dir / "agents").mkdir(exist_ok=True)
(settings.log_dir / "errors").mkdir(exist_ok=True)
(settings.log_dir / "sessions").mkdir(exist_ok=True)
