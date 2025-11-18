"""
Planner Agent - Decomposes farmer queries into subtasks
"""
import sys
from pathlib import Path
from typing import Dict, Any, List

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from google.adk.agents import Agent
from config.settings import settings, AGENT_CONFIGS
from tools.callbacks.json_logger import JSONTimeSeriesLogger, AgriAssistCallback
from tools.models.agent_outputs import PlannerOutput, TaskInfo


# Initialize logger
logger = JSONTimeSeriesLogger(settings.log_dir)
callback = AgriAssistCallback(logger, "planner", "adk")


def create_execution_plan(query: str, context: Dict[str, Any]) -> Dict[str, Any]:
    """
    Create execution plan for farmer query
    
    Args:
        query: Farmer's question or request
        context: Context information (location, crop, language, etc.)
    
    Returns:
        Execution plan with agent sequence and priorities
    """
    callback.on_tool_call(
        tool_name="create_execution_plan",
        tool_input={"query": query, "context": context},
        tool_output={"status": "plan_created"},
        latency_ms=0
    )
    
    # Determine required agents based on query analysis
    output = PlannerOutput(
        parallel_tasks=[
            TaskInfo(agent="weather", priority=1, required=True),
            TaskInfo(agent="rag_researcher", priority=1, required=True)
        ],
        sequential_tasks=[
            TaskInfo(agent="pest_disease", priority=2, required=False),
            TaskInfo(agent="fertilizer", priority=3, required=False),
            TaskInfo(agent="market_price", priority=4, required=False),
            TaskInfo(agent="validator", priority=5, required=True),
            TaskInfo(agent="translation", priority=6, required=True)
        ],
        execution_strategy="parallel_first_then_sequential",
        confidence_threshold=settings.confidence_threshold
    )
    
    # Save structured output to file
    output.save_to_file(settings.outputs_dir, logger.session_id)
    
    return output.model_dump()


# Planner Agent
planner_agent = Agent(
    name=AGENT_CONFIGS["planner"]["name"],
    model=AGENT_CONFIGS["planner"]["model"],
    description=AGENT_CONFIGS["planner"]["description"],
    instruction=(
        "You are an intelligent planner for agricultural queries. "
        "Analyze the farmer's question and create an optimal execution plan. "
        "\n\n"
        "Consider:\n"
        "- What information does the farmer need?\n"
        "- Which agents should be invoked?\n"
        "- What's the optimal execution order?\n"
        "- Which tasks can run in parallel?\n"
        "\n"
        "Common query types:\n"
        "- Weather queries → Weather agent\n"
        "- Pest/disease problems → Pest agent + RAG\n"
        "- Fertilizer advice → Fertilizer agent + Soil data\n"
        "- Market prices → Market price agent\n"
        "- Government schemes → RAG agent\n"
        "\n"
        "Always include:\n"
        "1. Weather agent (for context)\n"
        "2. RAG researcher (for knowledge retrieval)\n"
        "3. Validator (for accuracy)\n"
        "4. Translation (for bilingual output)"
    ),
    tools=[create_execution_plan],
)

# ADK expects root_agent
root_agent = planner_agent
