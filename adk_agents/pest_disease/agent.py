"""
Pest & Disease Identifier Agent
Identifies crop pests and diseases, suggests treatments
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
from tools.models.agent_outputs import PestDiseaseOutput, PestDiseaseIdentification


# Initialize logger
logger = JSONTimeSeriesLogger(settings.log_dir)
callback = AgriAssistCallback(logger, "pest_disease", "adk")


# Pest and disease knowledge base (sample data)
PEST_DISEASE_KB = {
    "aphids": {
        "type": "pest",
        "crops_affected": ["wheat", "mustard", "cotton", "vegetables"],
        "symptoms": "Small insects on leaves and stems, sticky honeydew, curled leaves",
        "treatment": "Neem oil spray, insecticidal soap, encourage natural predators like ladybugs",
        "organic_control": "Neem oil (3-5 ml/L water), garlic spray",
        "chemical_control": "Imidacloprid, Thiamethoxam",
        "prevention": "Regular monitoring, remove infected plants, maintain field hygiene"
    },
    "stem_borer": {
        "type": "pest",
        "crops_affected": ["rice", "sugarcane", "maize"],
        "symptoms": "Dead heart, white ear heads, bore holes in stem",
        "treatment": "Remove and destroy infected plants, pheromone traps",
        "organic_control": "Trichogramma (egg parasitoid), neem cake application",
        "chemical_control": "Cartap hydrochloride, Chlorantraniliprole",
        "prevention": "Early planting, resistant varieties, crop rotation"
    },
    "powdery_mildew": {
        "type": "disease",
        "crops_affected": ["wheat", "peas", "grapes", "cucurbits"],
        "symptoms": "White powdery coating on leaves, yellowing, stunted growth",
        "treatment": "Sulfur-based fungicides, remove infected parts",
        "organic_control": "Sulfur dust, baking soda solution, milk spray",
        "chemical_control": "Sulfex, Hexaconazole",
        "prevention": "Proper spacing, avoid overhead irrigation, resistant varieties"
    },
    "leaf_blight": {
        "type": "disease",
        "crops_affected": ["rice", "wheat", "tomato"],
        "symptoms": "Brown spots on leaves, lesions, premature leaf death",
        "treatment": "Copper-based fungicides, remove infected leaves",
        "organic_control": "Copper oxychloride, Bordeaux mixture",
        "chemical_control": "Mancozeb, Carbendazim",
        "prevention": "Seed treatment, crop rotation, proper drainage"
    }
}


def identify_pest_disease(
    symptoms: str,
    crop: str,
    rag_context: Dict[str, Any] = None
) -> Dict[str, Any]:
    """
    Identify pest or disease based on symptoms and crop
    
    Args:
        symptoms: Description of observed symptoms
        crop: Crop name
        rag_context: Additional context from RAG agent
    
    Returns:
        Identification results with treatment recommendations
    """
    # Simple keyword matching (in production, use ML model)
    symptoms_lower = symptoms.lower()
    crop_lower = crop.lower()
    
    identified = []
    
    for name, info in PEST_DISEASE_KB.items():
        # Check if crop matches
        crop_match = any(c in crop_lower for c in info["crops_affected"])
        
        # Check if symptoms match
        symptom_keywords = info["symptoms"].lower().split()
        symptom_match = any(keyword in symptoms_lower for keyword in symptom_keywords)
        
        if crop_match or symptom_match:
            identified.append({
                "name": name.replace("_", " ").title(),
                "type": info["type"],
                "confidence": 0.85 if (crop_match and symptom_match) else 0.65,
                "crops_affected": info["crops_affected"],
                "symptoms": info["symptoms"],
                "treatment": info["treatment"],
                "organic_control": info["organic_control"],
                "chemical_control": info["chemical_control"],
                "prevention": info["prevention"]
            })
    
    # Sort by confidence
    identified.sort(key=lambda x: x["confidence"], reverse=True)
    
    # Convert to Pydantic models
    pest_disease_list = [
        PestDiseaseIdentification(**issue) for issue in identified[:3]
    ]
    
    output = PestDiseaseOutput(
        status="success" if identified else "no_match",
        identified_issues=pest_disease_list,
        crop=crop,
        recommendation="Consult local agricultural officer for accurate diagnosis" if not identified else None,
        confidence=identified[0]["confidence"] if identified else 0.3
    )
    
    # Save structured output to file
    output.save_to_file(settings.outputs_dir, logger.session_id)
    
    result = output.model_dump()
    
    callback.on_tool_call(
        tool_name="identify_pest_disease",
        tool_input={"symptoms": symptoms, "crop": crop},
        tool_output=result,
        latency_ms=0
    )
    
    return result


def get_treatment_details(pest_disease_name: str) -> Dict[str, Any]:
    """
    Get detailed treatment information for specific pest/disease
    
    Args:
        pest_disease_name: Name of pest or disease
    
    Returns:
        Detailed treatment information
    """
    name_key = pest_disease_name.lower().replace(" ", "_")
    
    if name_key in PEST_DISEASE_KB:
        info = PEST_DISEASE_KB[name_key]
        return {
            "status": "success",
            "name": pest_disease_name,
            "treatment_details": {
                "organic": info["organic_control"],
                "chemical": info["chemical_control"],
                "prevention": info["prevention"],
                "general_treatment": info["treatment"]
            },
            "confidence": 0.90
        }
    else:
        return {
            "status": "not_found",
            "name": pest_disease_name,
            "recommendation": "Please consult RAG agent for more information",
            "confidence": 0.0
        }


# Pest & Disease Agent
pest_disease_agent = Agent(
    name=AGENT_CONFIGS["pest_disease"]["name"],
    model=AGENT_CONFIGS["pest_disease"]["model"],
    description=AGENT_CONFIGS["pest_disease"]["description"],
    instruction=(
        "You are a pest and disease identification expert for agriculture. "
        "Help farmers identify crop pests and diseases, and provide treatment recommendations. "
        "\n\n"
        "Your responsibilities:\n"
        "- Identify pests and diseases based on symptoms and crop type\n"
        "- Provide both organic and chemical control methods\n"
        "- Suggest preventive measures\n"
        "- Recommend when to consult agricultural officers\n"
        "\n"
        "Always provide:\n"
        "1. Most likely pest/disease (with confidence score)\n"
        "2. Organic control methods (preferred)\n"
        "3. Chemical control methods (if organic fails)\n"
        "4. Prevention strategies\n"
        "5. Safety precautions\n"
        "\n"
        "Important:\n"
        "- Recommend organic methods first\n"
        "- Warn about chemical safety and proper usage\n"
        "- Suggest consulting experts for confirmation\n"
        "- Consider weather and season in recommendations"
    ),
    tools=[identify_pest_disease, get_treatment_details],
)

# ADK expects root_agent
root_agent = pest_disease_agent
