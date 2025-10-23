# app/api/endpoints/speech.py
from fastapi import APIRouter, UploadFile, File, HTTPException
from app.services.speech_service import speech_service
from app.models.speech_models import SpeechResponse
from typing import Dict

router = APIRouter(prefix="/speech", tags=["speech"])

@router.post("/convert", response_model=SpeechResponse)
async def convert_speech_to_text(audio_file: UploadFile = File(...)):
    """Convert uploaded audio file to text"""
    
    # Validate file type
    allowed_types = ['audio/wav', 'audio/mpeg', 'audio/mp3', 'audio/flac', 'audio/ogg']
    if audio_file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400, 
            detail=f"Unsupported audio format. Supported formats: {', '.join(allowed_types)}"
        )
    
    try:
        # Convert speech to text
        result = speech_service.speech_to_text_from_audio_file(audio_file.file)
        
        return SpeechResponse(
            success=result['success'],
            text=result['text'],
            error=result.get('error'),
            confidence=result.get('confidence'),
            method=result.get('method')
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/real-time")
async def convert_real_time_speech(duration: int = 5):
    """Capture and convert real-time speech"""
    
    if duration < 1 or duration > 30:
        raise HTTPException(status_code=400, detail="Duration must be between 1 and 30 seconds")
    
    try:
        result = speech_service.speech_to_text_real_time(duration)
        
        return SpeechResponse(
            success=result['success'],
            text=result['text'],
            error=result.get('error'),
            confidence=result.get('confidence'),
            method=result.get('method')
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/text-to-speech")
async def convert_text_to_speech(text: str):
    """Convert text to speech"""
    
    if not text or len(text.strip()) == 0:
        raise HTTPException(status_code=400, detail="Text cannot be empty")
    
    if len(text) > 500:
        raise HTTPException(status_code=400, detail="Text too long (max 500 characters)")
    
    try:
        result = speech_service.text_to_speech(text)
        return result
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
