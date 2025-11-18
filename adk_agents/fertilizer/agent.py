"""
Fertilizer Recommendation Agent
Provides fertilizer recommendations based on soil and crop data
"""
import sys
from pathlib import Path
from typing import Dict, Any, List, Optional
import httpx

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from google.adk.agents import Agent
from config.settings import settings, AGENT_CONFIGS
from tools.callbacks.json_logger import JSONTimeSeriesLogger, AgriAssistCallback


# Initialize logger
logger = JSONTimeSeriesLogger(settings.log_dir)
callback = AgriAssistCallback(logger, "fertilizer", "adk")


# Crop-specific fertilizer recommendations (NPK ratio)
CROP_FERTILIZER_DB = {
    "rice": {
        "npk_ratio": "120:60:40",
        "basal_application": {"urea": 26, "ssp": 375, "mop": 67},
        "top_dressing": [
            {"stage": "tillering", "urea_kg_per_hectare": 26},
            {"stage": "panicle_initiation", "urea_kg_per_hectare": 26}
        ],
        "micronutrients": "Zinc sulfate (25 kg/ha)",
        "organic": "FYM (10 ton/ha), vermicompost (5 ton/ha)"
    },
    "wheat": {
        "npk_ratio": "120:60:40",
        "basal_application": {"urea": 52, "dap": 130, "mop": 67},
        "top_dressing": [
            {"stage": "crown_root_initiation", "urea_kg_per_hectare": 52},
            {"stage": "flowering", "urea_kg_per_hectare": 44}
        ],
        "micronutrients": "Zinc sulfate (25 kg/ha)",
        "organic": "FYM (8-10 ton/ha)"
    },
    "maize": {
        "npk_ratio": "150:75:75",
        "basal_application": {"urea": 65, "dap": 163, "mop": 125},
        "top_dressing": [
            {"stage": "knee_high", "urea_kg_per_hectare": 108}
        ],
        "micronutrients": "Zinc sulfate (25 kg/ha)",
        "organic": "FYM (10-15 ton/ha)"
    },
    "cotton": {
        "npk_ratio": "120:60:60",
        "basal_application": {"urea": 52, "ssp": 375, "mop": 100},
        "top_dressing": [
            {"stage": "flowering", "urea_kg_per_hectare": 52},
            {"stage": "boll_formation", "urea_kg_per_hectare": 52}
        ],
        "micronutrients": "Boron, Zinc",
        "organic": "FYM (10 ton/ha), neem cake (500 kg/ha)"
    },
    "vegetables": {
        "npk_ratio": "100:50:50",
        "basal_application": {"urea": 43, "ssp": 313, "mop": 83},
        "top_dressing": [
            {"stage": "vegetative_growth", "urea_kg_per_hectare": 43},
            {"stage": "flowering", "urea_kg_per_hectare": 43}
        ],
        "micronutrients": "Mixed micronutrients",
        "organic": "Vermicompost (5-8 ton/ha)"
    }
}


def get_soil_data(location: str, coordinates: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
    """
    Fetch soil data via MCP Soil Server or ISRIC SoilGrids API
    
    Args:
        location: Location name
        coordinates: lat/lon coordinates (optional)
    
    Returns:
        Soil properties (pH, organic carbon, texture, etc.)
    """
    # Placeholder: In production, use ISRIC SoilGrids API or soil testing data
    # For now, returning mock data
    
    try:
        # Mock soil data based on location (India-specific)
        soil_data = {
            "status": "success",
            "location": location,
            "soil_type": "loam",
            "ph": 6.8,
            "organic_carbon": 0.6,
            "nitrogen": "medium",
            "phosphorus": "low",
            "potassium": "medium",
            "texture": "loamy",
            "recommendation": "Soil is suitable for most crops. Add phosphorus fertilizers.",
            "source": "SoilGrids (mock data)",
            "confidence": 0.75
        }
        
        callback.on_tool_call(
            tool_name="get_soil_data",
            tool_input={"location": location},
            tool_output=soil_data,
            latency_ms=0
        )
        
        return soil_data
        
    except Exception as e:
        callback.on_error(f"Soil data fetch failed: {str(e)}")
        return {"status": "error", "error": str(e)}


def recommend_fertilizer(
    crop: str,
    soil_data: Dict[str, Any],
    area_hectares: float = 1.0
) -> Dict[str, Any]:
    """
    Recommend fertilizer based on crop and soil data
    
    Args:
        crop: Crop name
        soil_data: Soil test results
        area_hectares: Farm area in hectares
    
    Returns:
        Fertilizer recommendations with dosage and timing
    """
    crop_lower = crop.lower()
    
    # Find matching crop
    fertilizer_rec = None
    for crop_key, rec in CROP_FERTILIZER_DB.items():
        if crop_key in crop_lower:
            fertilizer_rec = rec.copy()
            break
    
    if not fertilizer_rec:
        return {
            "status": "crop_not_found",
            "crop": crop,
            "recommendation": "Please consult RAG agent for fertilizer information",
            "confidence": 0.0
        }
    
    # Adjust recommendations based on soil data
    adjustments = []
    if soil_data.get("phosphorus") == "low":
        adjustments.append("Increase phosphorus application by 25%")
    if soil_data.get("potassium") == "low":
        adjustments.append("Increase potassium application by 20%")
    if soil_data.get("ph", 7.0) < 6.0:
        adjustments.append("Apply lime to increase soil pH")
    elif soil_data.get("ph", 7.0) > 8.0:
        adjustments.append("Apply gypsum to decrease soil pH")
    
    # Scale by area
    basal = {k: round(v * area_hectares, 2) for k, v in fertilizer_rec["basal_application"].items()}
    top_dressing = [
        {**stage, "urea_kg_per_hectare": round(stage["urea_kg_per_hectare"] * area_hectares, 2)}
        for stage in fertilizer_rec["top_dressing"]
    ]
    
    result = {
        "status": "success",
        "crop": crop,
        "area_hectares": area_hectares,
        "npk_ratio": fertilizer_rec["npk_ratio"],
        "basal_application": basal,
        "top_dressing": top_dressing,
        "micronutrients": fertilizer_rec["micronutrients"],
        "organic_alternatives": fertilizer_rec["organic"],
        "soil_based_adjustments": adjustments if adjustments else ["No adjustments needed"],
        "confidence": 0.88,
        "notes": [
            "Split nitrogen application for better efficiency",
            "Apply fertilizers based on soil test results",
            "Prefer organic fertilizers when possible",
            "Ensure proper irrigation after application"
        ]
    }
    
    callback.on_tool_call(
        tool_name="recommend_fertilizer",
        tool_input={"crop": crop, "area_hectares": area_hectares},
        tool_output=result,
        latency_ms=0
    )
    
    return result


# Fertilizer Agent
fertilizer_agent = Agent(
    name=AGENT_CONFIGS["fertilizer"]["name"],
    model=AGENT_CONFIGS["fertilizer"]["model"],
    description=AGENT_CONFIGS["fertilizer"]["description"],
    instruction=(
        "You are a fertilizer recommendation specialist for agriculture. "
        "Provide crop-specific, soil-based fertilizer recommendations to optimize yield. "
        "\n\n"
        "Your responsibilities:\n"
        "- Recommend NPK ratios based on crop requirements\n"
        "- Adjust recommendations based on soil test results\n"
        "- Provide application timing and dosage\n"
        "- Suggest organic alternatives\n"
        "- Include micronutrient recommendations\n"
        "\n"
        "Always provide:\n"
        "1. NPK ratio and quantities\n"
        "2. Basal application amounts\n"
        "3. Top-dressing schedule with stages\n"
        "4. Organic fertilizer alternatives\n"
        "5. Micronutrient requirements\n"
        "6. Application best practices\n"
        "\n"
        "Important guidelines:\n"
        "- Base recommendations on actual soil test results when available\n"
        "- Promote balanced fertilization (not just nitrogen)\n"
        "- Encourage organic amendments\n"
        "- Warn about over-fertilization risks\n"
        "- Consider crop stage and weather conditions"
    ),
    tools=[get_soil_data, recommend_fertilizer],
)

# ADK expects root_agent
root_agent = fertilizer_agent
