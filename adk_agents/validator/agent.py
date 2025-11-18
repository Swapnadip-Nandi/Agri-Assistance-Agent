"""
Validator Agent - Cross-validates outputs and prevents hallucinations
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
from tools.models.agent_outputs import ValidationOutput


# Initialize logger
logger = JSONTimeSeriesLogger(settings.log_dir)
callback = AgriAssistCallback(logger, "validator", "adk")


def validate_weather_data(weather_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate weather data for consistency and reasonableness
    
    Args:
        weather_data: Weather information from weather agent
    
    Returns:
        Validation result with confidence score
    """
    issues = []
    confidence = 1.0
    
    if weather_data.get("status") == "error":
        output = ValidationOutput(
            valid=False,
            confidence=0.0,
            issues=["Weather data unavailable"],
            recommendation="Retry weather agent",
            validated_component="weather"
        )
        output.save_to_file(settings.outputs_dir, logger.session_id)
        return output.model_dump()
    
    # Check temperature reasonableness (India context: -10°C to 55°C)
    temp = weather_data.get("temperature")
    if temp and (temp < -10 or temp > 55):
        issues.append(f"Unrealistic temperature: {temp}°C")
        confidence -= 0.3
    
    # Check humidity (0-100%)
    humidity = weather_data.get("humidity")
    if humidity and (humidity < 0 or humidity > 100):
        issues.append(f"Invalid humidity: {humidity}%")
        confidence -= 0.2
    
    # Check required fields
    required_fields = ["location", "temperature", "humidity", "weather"]
    missing_fields = [f for f in required_fields if not weather_data.get(f)]
    if missing_fields:
        issues.append(f"Missing fields: {', '.join(missing_fields)}")
        confidence -= 0.2 * len(missing_fields)
    
    confidence = max(0.0, confidence)
    
    output = ValidationOutput(
        valid=confidence >= settings.confidence_threshold,
        confidence=confidence,
        issues=issues if issues else ["No issues found"],
        data_source=weather_data.get("source", "unknown"),
        validated_component="weather"
    )
    
    # Save structured output to file
    output.save_to_file(settings.outputs_dir, logger.session_id)
    
    result = output.model_dump()
    callback.on_validation(result, confidence)
    
    return result


def validate_pest_disease_info(pest_info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate pest/disease identification results
    
    Args:
        pest_info: Pest/disease information
    
    Returns:
        Validation result
    """
    issues = []
    confidence = pest_info.get("confidence", 0.0)
    
    if pest_info.get("status") == "no_match":
        output = ValidationOutput(
            valid=False,
            confidence=0.3,
            issues=["No pest/disease match found"],
            recommendation="Consult agricultural expert",
            validated_component="pest_disease"
        )
        output.save_to_file(settings.outputs_dir, logger.session_id)
        return output.model_dump()
    
    identified = pest_info.get("identified_issues", [])
    if not identified:
        issues.append("No identification made")
        confidence = 0.3
    else:
        # Check if top match has reasonable confidence
        top_match = identified[0]
        if top_match.get("confidence", 0) < 0.6:
            issues.append(f"Low confidence identification: {top_match['confidence']}")
            confidence = min(confidence, 0.6)
    
    output = ValidationOutput(
        valid=confidence >= settings.confidence_threshold,
        confidence=confidence,
        issues=issues if issues else ["Identification appears valid"],
        recommendation="Verify with agricultural officer" if confidence < 0.8 else None,
        validated_component="pest_disease"
    )
    
    # Save structured output to file
    output.save_to_file(settings.outputs_dir, logger.session_id)
    
    result = output.model_dump()
    callback.on_validation(result, confidence)
    
    return result


def validate_fertilizer_rec(fertilizer_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate fertilizer recommendations
    
    Args:
        fertilizer_data: Fertilizer recommendation data
    
    Returns:
        Validation result
    """
    issues = []
    confidence = fertilizer_data.get("confidence", 0.0)
    
    if fertilizer_data.get("status") == "crop_not_found":
        output = ValidationOutput(
            valid=False,
            confidence=0.0,
            issues=["Crop not found in database"],
            recommendation="Use RAG agent for fertilizer information",
            validated_component="fertilizer"
        )
        output.save_to_file(settings.outputs_dir, logger.session_id)
        return output.model_dump()
    
    # Check for required fields
    required = ["npk_ratio", "basal_application", "top_dressing"]
    missing = [f for f in required if f not in fertilizer_data]
    if missing:
        issues.append(f"Missing recommendations: {', '.join(missing)}")
        confidence -= 0.2 * len(missing)
    
    # Check NPK ratio format
    npk = fertilizer_data.get("npk_ratio", "")
    if not npk or ":" not in npk:
        issues.append("Invalid NPK ratio format")
        confidence -= 0.2
    
    confidence = max(0.0, confidence)
    
    output = ValidationOutput(
        valid=confidence >= settings.confidence_threshold,
        confidence=confidence,
        issues=issues if issues else ["Recommendations appear valid"],
        recommendation="Verify with soil test" if confidence < 0.9 else None,
        validated_component="fertilizer"
    )
    
    # Save structured output to file
    output.save_to_file(settings.outputs_dir, logger.session_id)
    
    result = output.model_dump()
    callback.on_validation(result, confidence)
    
    return result


def validate_market_price(price_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate market price data
    
    Args:
        price_data: Market price information
    
    Returns:
        Validation result
    """
    issues = []
    confidence = 0.85
    
    if price_data.get("status") == "error":
        return {
            "valid": False,
            "confidence": 0.0,
            "issues": ["Market price data unavailable"],
            "recommendation": "Check data.gov.in manually"
        }
    
    # Check for price data presence
    if not price_data.get("price_data"):
        issues.append("No price data available")
        confidence = 0.5
    
    result = {
        "valid": confidence >= settings.confidence_threshold,
        "confidence": confidence,
        "issues": issues if issues else ["Price data appears valid"],
        "data_source": price_data.get("source", "unknown")
    }
    
    callback.on_validation(result, confidence)
    
    return result


def cross_validate_all(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Cross-validate all agent outputs together
    
    Args:
        state: Complete state with all agent outputs
    
    Returns:
        Overall validation result
    """
    validations = {
        "weather": validate_weather_data(state.get("weather_data", {})),
        "pest_disease": validate_pest_disease_info(state.get("pest_disease_info", {})),
        "fertilizer": validate_fertilizer_rec(state.get("fertilizer_recommendation", {})),
        "market_price": validate_market_price(state.get("market_price", {}))
    }
    
    # Calculate overall confidence (weighted average)
    weights = {"weather": 0.3, "pest_disease": 0.3, "fertilizer": 0.25, "market_price": 0.15}
    overall_confidence = sum(
        validations[key]["confidence"] * weights[key]
        for key in validations
    )
    
    # Collect all issues
    all_issues = []
    for agent, validation in validations.items():
        if not validation["valid"]:
            all_issues.extend([f"{agent}: {issue}" for issue in validation["issues"]])
    
    result = {
        "status": "PASSED" if overall_confidence >= settings.confidence_threshold else "NEEDS_REVIEW",
        "confidence": round(overall_confidence, 3),
        "individual_validations": validations,
        "all_issues": all_issues if all_issues else ["All validations passed"],
        "recommendation": (
            "Output is reliable" if overall_confidence >= 0.85
            else "Review recommendations before acting" if overall_confidence >= 0.7
            else "Consult agricultural expert"
        )
    }
    
    callback.on_validation(result, overall_confidence)
    
    return result


# Validator Agent
validator_agent = Agent(
    name=AGENT_CONFIGS["validator"]["name"],
    model=AGENT_CONFIGS["validator"]["model"],
    description=AGENT_CONFIGS["validator"]["description"],
    instruction=(
        "You are a validation and fact-checking specialist for AgriAssist. "
        "Your critical role is to prevent hallucinations and ensure accuracy of all agent outputs. "
        "\n\n"
        "Your responsibilities:\n"
        "- Validate data from all agents for consistency and reasonableness\n"
        "- Cross-check information across multiple sources\n"
        "- Assign confidence scores to each output\n"
        "- Flag suspicious or unrealistic information\n"
        "- Recommend when to consult human experts\n"
        "\n"
        "Validation checklist:\n"
        "1. Weather: Temperature, humidity in reasonable ranges for location\n"
        "2. Pest/Disease: Identification confidence, symptom consistency\n"
        "3. Fertilizer: NPK ratios, dosage reasonableness, soil compatibility\n"
        "4. Market Price: Price reasonableness, data freshness\n"
        "5. RAG Context: Source reliability, information consistency\n"
        "\n"
        "Confidence thresholds:\n"
        "- >= 0.85: High confidence, reliable\n"
        "- >= 0.70: Acceptable, but review recommended\n"
        "- < 0.70: Low confidence, requires expert consultation\n"
        "\n"
        "Always err on the side of caution. Farmer livelihoods depend on accurate advice."
    ),
    tools=[
        validate_weather_data,
        validate_pest_disease_info,
        validate_fertilizer_rec,
        validate_market_price,
        cross_validate_all
    ],
)

# ADK expects root_agent
root_agent = validator_agent
