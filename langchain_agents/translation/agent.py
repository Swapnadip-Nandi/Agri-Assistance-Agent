"""
Translation Agent with A2A Server
English ↔ Hindi translation using Helsinki-NLP models
"""
import sys
from pathlib import Path
from typing import Dict, Any
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn
from transformers import MarianMTModel, MarianTokenizer

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from config.settings import settings
from tools.callbacks.json_logger import JSONTimeSeriesLogger, AgriAssistCallback


# Initialize logger
logger = JSONTimeSeriesLogger(settings.log_dir)
callback = AgriAssistCallback(logger, "translation", "langchain")


# Load translation models
print("Loading translation models...")
model_en_hi = MarianMTModel.from_pretrained(settings.translation_model_en_hi)
tokenizer_en_hi = MarianTokenizer.from_pretrained(settings.translation_model_en_hi)

model_hi_en = MarianMTModel.from_pretrained(settings.translation_model_hi_en)
tokenizer_hi_en = MarianTokenizer.from_pretrained(settings.translation_model_hi_en)
print("Translation models loaded successfully!")


def translate_text(text: str, source_lang: str, target_lang: str) -> Dict[str, Any]:
    """
    Translate text between English and Hindi
    
    Args:
        text: Text to translate
        source_lang: Source language ('en' or 'hi')
        target_lang: Target language ('en' or 'hi')
    
    Returns:
        Translation result
    """
    try:
        if source_lang == "en" and target_lang == "hi":
            # English to Hindi
            inputs = tokenizer_en_hi(text, return_tensors="pt", padding=True, truncation=True, max_length=512)
            outputs = model_en_hi.generate(**inputs)
            translated = tokenizer_en_hi.decode(outputs[0], skip_special_tokens=True)
            
        elif source_lang == "hi" and target_lang == "en":
            # Hindi to English
            inputs = tokenizer_hi_en(text, return_tensors="pt", padding=True, truncation=True, max_length=512)
            outputs = model_hi_en.generate(**inputs)
            translated = tokenizer_hi_en.decode(outputs[0], skip_special_tokens=True)
            
        else:
            return {
                "status": "error",
                "error": f"Unsupported language pair: {source_lang} -> {target_lang}",
                "translated_text": text,
                "confidence": 0.0
            }
        
        result = {
            "status": "success",
            "original_text": text,
            "translated_text": translated,
            "source_lang": source_lang,
            "target_lang": target_lang,
            "model": settings.translation_model_en_hi if source_lang == "en" else settings.translation_model_hi_en,
            "confidence": 0.90
        }
        
        callback.on_tool_call(
            tool_name="translate_text",
            tool_input={"text": text[:100], "source_lang": source_lang, "target_lang": target_lang},
            tool_output=result,
            latency_ms=0
        )
        
        return result
        
    except Exception as e:
        callback.on_error(f"Translation failed: {str(e)}")
        return {
            "status": "error",
            "error": str(e),
            "translated_text": text,
            "confidence": 0.0
        }


def translate_bilingual(text: str, source_lang: str = "en") -> Dict[str, Any]:
    """
    Translate to both English and Hindi
    
    Args:
        text: Text to translate
        source_lang: Source language ('en' or 'hi')
    
    Returns:
        Bilingual translation result
    """
    try:
        if source_lang == "en":
            # Translate to Hindi
            hindi_result = translate_text(text, "en", "hi")
            return {
                "status": "success",
                "english": text,
                "hindi": hindi_result["translated_text"],
                "confidence": hindi_result["confidence"]
            }
        else:
            # Translate to English
            english_result = translate_text(text, "hi", "en")
            return {
                "status": "success",
                "english": english_result["translated_text"],
                "hindi": text,
                "confidence": english_result["confidence"]
            }
    except Exception as e:
        callback.on_error(f"Bilingual translation failed: {str(e)}")
        return {
            "status": "error",
            "error": str(e),
            "english": text if source_lang == "en" else "",
            "hindi": text if source_lang == "hi" else "",
            "confidence": 0.0
        }


# ============================================
# A2A Server Setup
# ============================================

app = FastAPI(title="Translation Agent A2A Server")


class TranslationRequest(BaseModel):
    text: str
    source_lang: str = "en"
    target_lang: str = "hi"
    bilingual: bool = False


class TranslationResponse(BaseModel):
    status: str
    original_text: str = None
    translated_text: str = None
    english: str = None
    hindi: str = None
    source_lang: str = None
    target_lang: str = None
    confidence: float


@app.post("/invoke", response_model=TranslationResponse)
async def invoke_translation_agent(request: TranslationRequest):
    """
    A2A endpoint for translation agent
    """
    try:
        event_id = callback.on_agent_start({
            "text": request.text[:100],
            "source_lang": request.source_lang,
            "target_lang": request.target_lang
        })
        
        if request.bilingual:
            result = translate_bilingual(request.text, request.source_lang)
        else:
            result = translate_text(request.text, request.source_lang, request.target_lang)
        
        callback.on_agent_end(result, event_id)
        
        return TranslationResponse(**result)
    except Exception as e:
        callback.on_error(str(e))
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    return {"status": "healthy", "agent": "translation"}


if __name__ == "__main__":
    print(f"Starting Translation A2A Server on port 8002...")
    uvicorn.run(app, host="0.0.0.0", port=8002)
