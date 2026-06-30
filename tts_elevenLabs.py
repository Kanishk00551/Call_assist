import os
import httpx
from dotenv import load_dotenv

from dotenv import load_dotenv
import os
load_dotenv(dotenv_path=r"E:\property_ai\.env")

ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY")
ELEVENLABS_VOICE_ID = os.getenv("ELEVENLABS_VOICE_ID")

async def text_to_speech(text: str) -> bytes:
    """
    Converts AI response text to audio bytes using ElevenLabs.
    Returns raw audio that we stream back to the caller via Twilio.
    """
    
    # Add natural filler before actual response
    # This plays instantly while AI is still thinking
    print(f"Converting to speech: {text}")
    
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVENLABS_VOICE_ID}"
    
    headers = {
        "xi-api-key": ELEVENLABS_API_KEY,
        "Content-Type": "application/json"
    }
    
    payload = {
        "text": text,
        "model_id": "eleven_multilingual_v2",  # Supports Indian English well
        "voice_settings": {
            "stability": 0.5,          # 0 = more expressive, 1 = more stable
            "similarity_boost": 0.75,  # How closely to match the voice
            "style": 0.5,             # Speaking style intensity
            "use_speaker_boost": True  # Clearer audio quality
        }
    }
    
    async with httpx.AsyncClient() as client:
        response = await client.post(url, json=payload, headers=headers, timeout=30)
        
        if response.status_code == 200:
            print("Audio generated successfully")
            return response.content
        else:
            print(f"ElevenLabs error: {response.status_code} - {response.text}")
            return None

async def get_filler_audio(filler_type: str = "thinking") -> bytes:
    """
    Pre-generates short filler phrases to play while AI thinks.
    Hides the LLM latency completely — caller hears something instantly.
    """
    fillers = {
        "thinking": "Hmm, let me think about that...",
        "greeting": "Hello! Thanks for calling. How can I help you today?",
        "clarify": "Right, so just to understand you better...",
        "acknowledge": "I see, okay...",
    }
    
    text = fillers.get(filler_type, "One moment please...")
    return await text_to_speech(text)