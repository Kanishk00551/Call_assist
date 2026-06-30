import os
import io
import wave
import audioop
import asyncio
import pyttsx3
from dotenv import load_dotenv

load_dotenv(dotenv_path=r"E:\property_ai\.env")

def generate_speech_sync(text: str) -> bytes:
    engine = pyttsx3.init()
    engine.setProperty("rate", 165)
    engine.setProperty("volume", 0.9)
    
    temp_path = r"E:\property_ai\temp_audio.wav"
    engine.save_to_file(text, temp_path)
    engine.runAndWait()
    
    with open(temp_path, "rb") as f:
        return f.read()

def wav_to_mulaw(wav_bytes: bytes) -> bytes:
    """
    Convert WAV to mulaw 8khz using Python built-in audioop.
    No ffmpeg needed at all.
    """
    wav_buffer = io.BytesIO(wav_bytes)
    
    with wave.open(wav_buffer, "rb") as wav_file:
        channels = wav_file.getnchannels()
        sampwidth = wav_file.getsampwidth()
        framerate = wav_file.getframerate()
        frames = wav_file.readframes(wav_file.getnframes())
    
    # Convert to mono if stereo
    if channels == 2:
        frames = audioop.tomono(frames, sampwidth, 0.5, 0.5)
    
    # Convert sample width to 2 bytes if needed
    if sampwidth != 2:
        frames = audioop.lin2lin(frames, sampwidth, 2)
    
    # Resample to 8000hz
    frames, _ = audioop.ratecv(frames, 2, 1, framerate, 8000, None)
    
    # Convert to mulaw
    mulaw_frames = audioop.lin2ulaw(frames, 2)
    
    return mulaw_frames

async def text_to_speech(text: str) -> bytes:
    print(f"Converting to speech: {text}")
    
    try:
        loop = asyncio.get_event_loop()
        wav_bytes = await loop.run_in_executor(None, generate_speech_sync, text)
        
        if not wav_bytes or len(wav_bytes) < 100:
            print("TTS generated empty audio")
            return None
        
        mulaw_bytes = wav_to_mulaw(wav_bytes)
        print(f"Audio converted: {len(mulaw_bytes)} bytes")
        return mulaw_bytes
        
    except Exception as e:
        print(f"TTS error: {e}")
        return None

async def get_filler_audio(filler_type: str = "thinking") -> bytes:
    fillers = {
        "thinking": "Hmm, let me think about that.",
        "greeting": "Hello! Thanks for calling.",
        "clarify": "Right, let me understand.",
        "acknowledge": "I see, okay.",
    }
    text = fillers.get(filler_type, "One moment please.")
    return await text_to_speech(text)