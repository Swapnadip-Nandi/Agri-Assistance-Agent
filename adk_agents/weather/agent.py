"""
Weather Agent - Provides weather information via MCP
"""
import sys
from pathlib import Path
from typing import Dict, Any, Optional
import httpx

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from google.adk.agents import Agent
from config.settings import settings, AGENT_CONFIGS
from tools.callbacks.json_logger import JSONTimeSeriesLogger, AgriAssistCallback
from tools.models.agent_outputs import WeatherOutput


# Initialize logger
logger = JSONTimeSeriesLogger(settings.log_dir)
callback = AgriAssistCallback(logger, "weather", "adk")


def get_weather_data(location: str) -> Dict[str, Any]:
    """
    Fetch weather data via MCP Weather Server or direct API
    
    Args:
        location: Location name (city, district)
        coordinates: Optional lat/lon coordinates
    
    Returns:
        Weather data with temperature, humidity, rainfall forecast
    """
    # For now, using direct OpenWeatherMap API
    # Will be replaced with MCP server call once MCP server is running
    
    if not settings.openweather_api_key:
        callback.on_error("OpenWeatherMap API key not configured")
        output = WeatherOutput(
            status="error",
            location=location,
            error="API key not configured",
            confidence=0.0
        )
        output.save_to_file(settings.outputs_dir, logger.session_id)
        return output.model_dump()
    
    try:
        # Use OpenWeatherMap API
        params = {
            "q": location,
            "appid": settings.openweather_api_key,
            "units": "metric"
        }
        
        with httpx.Client(timeout=10.0) as client:
            response = client.get(
                f"{settings.openweather_base_url}/weather",
                params=params
            )
            response.raise_for_status()
            data = response.json()
            
            output = WeatherOutput(
                status="success",
                location=location,
                temperature=data["main"]["temp"],
                feels_like=data["main"]["feels_like"],
                humidity=data["main"]["humidity"],
                pressure=data["main"]["pressure"],
                weather=data["weather"][0]["description"],
                wind_speed=data["wind"]["speed"],
                clouds=data["clouds"]["all"],
                source="OpenWeatherMap",
                confidence=0.95
            )
            
            # Save structured output to file
            output.save_to_file(settings.outputs_dir, logger.session_id)
            
            weather_info = output.model_dump()
            
            callback.on_tool_call(
                tool_name="get_weather_data",
                tool_input={"location": location},
                tool_output=weather_info,
                latency_ms=response.elapsed.total_seconds() * 1000
            )
            
            return weather_info
            
    except Exception as e:
        callback.on_error(f"Weather API call failed: {str(e)}")
        output = WeatherOutput(
            status="error",
            location=location,
            error=str(e),
            confidence=0.0
        )
        output.save_to_file(settings.outputs_dir, logger.session_id)
        return output.model_dump()


def get_weather_forecast(location: str, days: int = 5) -> Dict[str, Any]:
    """
    Get weather forecast for next N days
    
    Args:
        location: Location name
        days: Number of days (1-5)
    
    Returns:
        Weather forecast data
    """
    if not settings.openweather_api_key:
        return {"status": "error", "error": "API key not configured"}
    
    try:
        params = {
            "q": location,
            "appid": settings.openweather_api_key,
            "units": "metric",
            "cnt": days
        }
        
        with httpx.Client(timeout=10.0) as client:
            response = client.get(
                f"{settings.openweather_base_url}/forecast",
                params=params
            )
            response.raise_for_status()
            data = response.json()
            
            forecast = {
                "status": "success",
                "location": location,
                "forecast": [
                    {
                        "date": item["dt_txt"],
                        "temperature": item["main"]["temp"],
                        "weather": item["weather"][0]["description"],
                        "rain_probability": item.get("pop", 0) * 100
                    }
                    for item in data["list"][:days * 8]  # 8 entries per day (3-hour intervals)
                ],
                "source": "OpenWeatherMap",
                "confidence": 0.90
            }
            
            return forecast
            
    except Exception as e:
        callback.on_error(f"Weather forecast failed: {str(e)}")
        return {"status": "error", "error": str(e)}


# Weather Agent
weather_agent = Agent(
    name=AGENT_CONFIGS["weather"]["name"],
    model=AGENT_CONFIGS["weather"]["model"],
    description=AGENT_CONFIGS["weather"]["description"],
    instruction=(
        "You are a weather information specialist for agricultural planning. "
        "Provide accurate, location-specific weather data to help farmers make informed decisions. "
        "\n\n"
        "Your responsibilities:\n"
        "- Fetch current weather conditions\n"
        "- Provide weather forecasts (up to 5 days)\n"
        "- Interpret weather data for agricultural context\n"
        "- Alert about adverse weather conditions\n"
        "\n"
        "Weather interpretation for farming:\n"
        "- Temperature: Ideal ranges for different crops\n"
        "- Humidity: Impact on pest/disease occurrence\n"
        "- Rainfall: Irrigation planning\n"
        "- Wind: Spraying operations feasibility\n"
        "\n"
        "Always mention the source and confidence level of weather data."
    ),
    tools=[get_weather_data, get_weather_forecast],
)

# ADK expects root_agent
root_agent = weather_agent
