"""
Orchestrator Agent - Root Agent for AgriAssist
Coordinates workflow, manages parallel/sequential execution, and calls LangChain agents via A2A
"""
import sys
from pathlib import Path
import httpx
from typing import Dict, Any, List
from google.adk.agents import Agent, SequentialAgent, ParallelAgent

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from config.settings import settings, AGENT_CONFIGS
from tools.callbacks.json_logger import JSONTimeSeriesLogger, AgriAssistCallback
from tools.models.agent_outputs import OrchestratorOutput


# Initialize JSON logger
logger = JSONTimeSeriesLogger(settings.log_dir)
callback = AgriAssistCallback(logger, "orchestrator", "adk")


def call_rag_agent_a2a(query: str, context: Dict[str, Any]) -> Dict[str, Any]:
    """
    Call RAG Researcher Agent via A2A protocol
    
    Args:
        query: User query for RAG retrieval
        context: Additional context (location, crop type, etc.)
    
    Returns:
        RAG research results with relevant documents
    """
    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.post(
                f"{settings.rag_agent_a2a_url}/invoke",
                json={"query": query, "context": context}
            )
            response.raise_for_status()
            result = response.json()
            
            callback.on_tool_call(
                tool_name="rag_agent_a2a",
                tool_input={"query": query, "context": context},
                tool_output=result,
                latency_ms=response.elapsed.total_seconds() * 1000
            )
            
            return result
    except Exception as e:
        callback.on_error(f"RAG A2A call failed: {str(e)}")
        return {"status": "error", "error": str(e), "results": []}


def call_translation_agent_a2a(text: str, source_lang: str, target_lang: str) -> Dict[str, Any]:
    """
    Call Translation Agent via A2A protocol
    
    Args:
        text: Text to translate
        source_lang: Source language code ('en' or 'hi')
        target_lang: Target language code ('en' or 'hi')
    
    Returns:
        Translation result
    """
    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.post(
                f"{settings.translation_agent_a2a_url}/invoke",
                json={"text": text, "source_lang": source_lang, "target_lang": target_lang}
            )
            response.raise_for_status()
            result = response.json()
            
            callback.on_tool_call(
                tool_name="translation_agent_a2a",
                tool_input={"text": text[:100], "source_lang": source_lang, "target_lang": target_lang},
                tool_output=result,
                latency_ms=response.elapsed.total_seconds() * 1000
            )
            
            return result
    except Exception as e:
        callback.on_error(f"Translation A2A call failed: {str(e)}")
        return {"status": "error", "error": str(e), "translated_text": text}


def call_market_price_agent_a2a(crop: str, location: str) -> Dict[str, Any]:
    """
    Call Market Price Analyzer Agent via A2A protocol
    
    Args:
        crop: Crop name
        location: Location/market name
    
    Returns:
        Market price analysis
    """
    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.post(
                f"{settings.market_price_agent_a2a_url}/invoke",
                json={"crop": crop, "location": location}
            )
            response.raise_for_status()
            result = response.json()
            
            callback.on_tool_call(
                tool_name="market_price_agent_a2a",
                tool_input={"crop": crop, "location": location},
                tool_output=result,
                latency_ms=response.elapsed.total_seconds() * 1000
            )
            
            return result
    except Exception as e:
        callback.on_error(f"Market Price A2A call failed: {str(e)}")
        return {"status": "error", "error": str(e), "price_data": {}}


def format_final_output(state: Dict[str, Any]) -> str:
    """
    Format final output in structured form using Pydantic
    
    Args:
        state: Complete state with all agent outputs
    
    Returns:
        Formatted JSON output
    """
    from datetime import datetime
    
    # Extract data from state
    farmer_query = state.get("farmer_query", {})
    weather_data = state.get("weather_data", {})
    rag_context = state.get("rag_context", {})
    pest_disease_info = state.get("pest_disease_info", {})
    fertilizer_rec = state.get("fertilizer_recommendation", {})
    market_price = state.get("market_price", {})
    validation_result = state.get("validation_result", {})
    translation = state.get("translation", {})
    
    # Create Pydantic structured output
    output = OrchestratorOutput(
        session_id=logger.session_id,
        timestamp=datetime.now().isoformat(),
        farmer_query=farmer_query,
        weather_data=weather_data,
        rag_context=rag_context,
        pest_disease_info=pest_disease_info,
        fertilizer_recommendation=fertilizer_rec,
        market_price=market_price,
        validation_result=validation_result,
        translation=translation,
        execution_summary={
            "agents_invoked": state.get("agents_invoked", []),
            "overall_confidence": validation_result.get("confidence", 0.0),
            "validation_status": validation_result.get("status", "UNKNOWN")
        }
    )
    
    # Save structured output to file
    output.save_to_file(settings.outputs_dir, logger.session_id)
    
    # Return JSON string
    return output.model_dump_json(indent=2)


# Root Orchestrator Agent
root_agent = Agent(
    name=AGENT_CONFIGS["orchestrator"]["name"],
    model=AGENT_CONFIGS["orchestrator"]["model"],
    description=AGENT_CONFIGS["orchestrator"]["description"],
    instruction=(
        "You are the main orchestrator for AgriAssist, a multi-agent system for Indian farmers. "
        "Your role is to coordinate all sub-agents, manage workflow execution, and provide "
        "comprehensive agricultural advice. "
        "\n\n"
        "Follow this workflow:\n"
        "1. Use the planner agent to decompose the farmer's query\n"
        "2. Execute parallel data gathering (weather + RAG research)\n"
        "3. Sequential execution: pest/disease → fertilizer → market price\n"
        "4. Validate all outputs for accuracy\n"
        "5. Translate to both English and Hindi\n"
        "6. Format structured output\n"
        "\n"
        "Always prioritize accuracy over speed. Reject outputs below 0.7 confidence threshold."
    ),
    tools=[
        call_rag_agent_a2a,
        call_translation_agent_a2a,
        call_market_price_agent_a2a,
        format_final_output,
    ],
)
