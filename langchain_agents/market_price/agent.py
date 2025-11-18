"""
Market Price Analyzer Agent with A2A Server
Fetches and analyzes crop market prices
"""
import sys
from pathlib import Path
from typing import Dict, Any, List
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn
import httpx
from datetime import datetime

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from config.settings import settings
from tools.callbacks.json_logger import JSONTimeSeriesLogger, AgriAssistCallback


# Initialize logger
logger = JSONTimeSeriesLogger(settings.log_dir)
callback = AgriAssistCallback(logger, "market_price", "langchain")


# Mock price database (in production, use data.gov.in API or web scraping)
MOCK_PRICE_DB = {
    "rice": {"modal_price": 2100, "min_price": 1950, "max_price": 2250, "unit": "quintal", "trend": "stable"},
    "wheat": {"modal_price": 2050, "min_price": 1900, "max_price": 2200, "unit": "quintal", "trend": "increasing"},
    "maize": {"modal_price": 1850, "min_price": 1700, "max_price": 2000, "unit": "quintal", "trend": "decreasing"},
    "cotton": {"modal_price": 6500, "min_price": 6000, "max_price": 7000, "unit": "quintal", "trend": "stable"},
    "sugarcane": {"modal_price": 350, "min_price": 320, "max_price": 380, "unit": "quintal", "trend": "increasing"},
    "soybean": {"modal_price": 4200, "min_price": 4000, "max_price": 4500, "unit": "quintal", "trend": "increasing"},
    "mustard": {"modal_price": 5400, "min_price": 5100, "max_price": 5700, "unit": "quintal", "trend": "stable"},
    "potato": {"modal_price": 1200, "min_price": 800, "max_price": 1600, "unit": "quintal", "trend": "volatile"},
    "onion": {"modal_price": 2500, "min_price": 2000, "max_price": 3000, "unit": "quintal", "trend": "volatile"},
    "tomato": {"modal_price": 1800, "min_price": 1200, "max_price": 2500, "unit": "quintal", "trend": "volatile"},
}


def fetch_crop_price(crop: str, location: str) -> Dict[str, Any]:
    """
    Fetch current crop prices from market APIs or databases
    
    Args:
        crop: Crop name
        location: Market/location name
    
    Returns:
        Market price data
    """
    try:
        crop_lower = crop.lower()
        
        # Find matching crop in database
        price_data = None
        for crop_key, data in MOCK_PRICE_DB.items():
            if crop_key in crop_lower or crop_lower in crop_key:
                price_data = data.copy()
                break
        
        if not price_data:
            return {
                "status": "not_found",
                "crop": crop,
                "location": location,
                "error": "Price data not available for this crop",
                "confidence": 0.0
            }
        
        result = {
            "status": "success",
            "crop": crop,
            "location": location,
            "date": datetime.now().strftime("%Y-%m-%d"),
            "modal_price": price_data["modal_price"],
            "min_price": price_data["min_price"],
            "max_price": price_data["max_price"],
            "unit": price_data["unit"],
            "trend": price_data["trend"],
            "source": "Market Database (mock data)",
            "confidence": 0.80
        }
        
        callback.on_tool_call(
            tool_name="fetch_crop_price",
            tool_input={"crop": crop, "location": location},
            tool_output=result,
            latency_ms=0
        )
        
        return result
        
    except Exception as e:
        callback.on_error(f"Price fetch failed: {str(e)}")
        return {
            "status": "error",
            "error": str(e),
            "crop": crop,
            "confidence": 0.0
        }


def analyze_market_trend(crop: str, location: str) -> Dict[str, Any]:
    """
    Analyze market trends and provide selling recommendations
    
    Args:
        crop: Crop name
        location: Market location
    
    Returns:
        Market analysis with recommendations
    """
    try:
        price_data = fetch_crop_price(crop, location)
        
        if price_data["status"] != "success":
            return price_data
        
        # Generate recommendations based on trend
        trend = price_data["trend"]
        modal_price = price_data["modal_price"]
        
        if trend == "increasing":
            recommendation = {
                "action": "Consider selling now or wait for 1-2 weeks",
                "reason": "Prices are increasing, favorable market conditions",
                "timing": "Good time to sell"
            }
        elif trend == "decreasing":
            recommendation = {
                "action": "Sell immediately if possible",
                "reason": "Prices are declining, market may weaken further",
                "timing": "Urgent: Sell as soon as possible"
            }
        elif trend == "volatile":
            recommendation = {
                "action": "Monitor prices daily, sell when price peaks",
                "reason": "Market is unstable, prices fluctuating significantly",
                "timing": "Wait for price peak within 3-5 days"
            }
        else:  # stable
            recommendation = {
                "action": "No urgency, sell at convenience",
                "reason": "Market is stable, prices consistent",
                "timing": "Flexible selling window"
            }
        
        result = {
            **price_data,
            "analysis": {
                "trend_description": f"Market is currently {trend}",
                "price_range": f"₹{price_data['min_price']} - ₹{price_data['max_price']} per {price_data['unit']}",
                "recommendation": recommendation,
                "confidence": 0.75
            }
        }
        
        return result
        
    except Exception as e:
        callback.on_error(f"Market analysis failed: {str(e)}")
        return {
            "status": "error",
            "error": str(e),
            "confidence": 0.0
        }


# ============================================
# A2A Server Setup
# ============================================

app = FastAPI(title="Market Price Analyzer A2A Server")


class MarketPriceRequest(BaseModel):
    crop: str
    location: str
    analysis: bool = True


class MarketPriceResponse(BaseModel):
    status: str
    crop: str
    location: str
    modal_price: int = None
    min_price: int = None
    max_price: int = None
    unit: str = None
    trend: str = None
    analysis: Dict[str, Any] = None
    confidence: float


@app.post("/invoke", response_model=MarketPriceResponse)
async def invoke_market_price_agent(request: MarketPriceRequest):
    """
    A2A endpoint for market price agent
    """
    try:
        event_id = callback.on_agent_start({"crop": request.crop, "location": request.location})
        
        if request.analysis:
            result = analyze_market_trend(request.crop, request.location)
        else:
            result = fetch_crop_price(request.crop, request.location)
        
        callback.on_agent_end(result, event_id)
        
        return MarketPriceResponse(**result)
    except Exception as e:
        callback.on_error(str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    return {"status": "healthy", "agent": "market_price"}


if __name__ == "__main__":
    print(f"Starting Market Price Analyzer A2A Server on port 8003...")
    uvicorn.run(app, host="0.0.0.0", port=8003)
