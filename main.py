import os
import json
import base64
import asyncio
from fastapi import FastAPI, Request, WebSocket
from fastapi.responses import Response
from fastapi.websockets import WebSocketDisconnect
from twilio.twiml.voice_response import VoiceResponse, Connect
from dotenv import load_dotenv

from voice.stt import get_deepgram_client, start_transcription, send_audio, stop_transcription
from voice.tts import text_to_speech, get_filler_audio
from agent import get_ai_response, clear_conversation

load_dotenv(dotenv_path=r"E:\property_ai\.env")

app = FastAPI()

print("Property Voice Agent starting...")

@app.get("/")
def health():
    return {"status": "Rahul is ready to take calls"}

@app.post("/incoming-call")
async def incoming_call(request: Request):
    print("Incoming call received!")
    
    host = request.headers.get("host")
    response = VoiceResponse()
    
    response.say(
        "Hello, thank you for calling DLF Magnolias. Please hold for a moment.",
        voice="Polly.Aditi",
        language="en-IN"
    )
    
    connect = Connect()
    connect.stream(url=f"wss://{host}/ws/audio")
    response.append(connect)
    
    return Response(content=str(response), media_type="application/xml")

@app.post("/call-status")
async def call_status(request: Request):
    form = await request.form()
    call_sid = form.get("CallSid")
    status = form.get("CallStatus")
    print(f"Call {call_sid} status: {status}")
    
    if status in ["completed", "failed", "busy", "no-answer"]:
        clear_conversation(call_sid)
    
    return Response(status_code=200)

@app.websocket("/ws/audio")
async def audio_websocket(websocket: WebSocket):
    await websocket.accept()
    print("WebSocket connection established")
    
    call_sid = None
    deepgram_client = get_deepgram_client()
    deepgram_connection = None
    stream_sid = None
    is_processing = False

    async def handle_transcript(transcript: str):
        nonlocal is_processing, stream_sid
        
        if is_processing:
            print("Still processing, skipping...")
            return
            
        is_processing = True
        
        try:
            # Step 1 — play filler instantly
            print("Playing filler while thinking...")
            filler_audio = await get_filler_audio("thinking")
            if filler_audio and stream_sid:
                await send_audio_to_twilio(websocket, filler_audio, stream_sid)
            
            # Step 2 — get AI response
            print("Getting AI response...")
            ai_response = await get_ai_response(call_sid, transcript)
            
            # Step 3 — convert to speech
            print("Converting to speech...")
            audio = await text_to_speech(ai_response)
            
            # Step 4 — send back to caller
            if audio and stream_sid:
                await send_audio_to_twilio(websocket, audio, stream_sid)
                print("Response sent to caller!")
                
        except Exception as e:
            print(f"Error handling transcript: {e}")
        finally:
            is_processing = False

    async def send_audio_to_twilio(ws: WebSocket, audio_bytes: bytes, sid: str):
        try:
            audio_b64 = base64.b64encode(audio_bytes).decode("utf-8")
            message = {
                "event": "media",
                "streamSid": sid,
                "media": {
                    "payload": audio_b64
                }
            }
            await ws.send_json(message)
        except Exception as e:
            print(f"Error sending audio to Twilio: {e}")

    # Start Deepgram connection
    try:
        deepgram_connection = await start_transcription(
            deepgram_client,
            handle_transcript
        )
        print("Deepgram transcription started")
    except Exception as e:
        print(f"Deepgram connection failed: {e}")
        deepgram_connection = None

    try:
        async for message in websocket.iter_text():
            data = json.loads(message)
            event = data.get("event")

            if event == "start":
                call_sid = data["start"].get("callSid")
                stream_sid = data["start"].get("streamSid")
                print(f"Call started - SID: {call_sid}")
                
                # Play welcome message
                welcome = await text_to_speech(
                    "Hello! I am Rahul from DLF Magnolias. "
                    "How can I help you today? "
                    "Feel free to ask me anything about the property."
                )
                if welcome and stream_sid:
                    await send_audio_to_twilio(websocket, welcome, stream_sid)

            elif event == "media":
                 if deepgram_connection is not None:
                    audio_payload = data["media"]["payload"]
                    audio_chunk = base64.b64decode(audio_payload)
                    await send_audio(deepgram_connection, audio_chunk)
    # silently skip if not connected yet — no print spam

            elif event == "stop":
                print(f"Call ended - SID: {call_sid}")
                break

    except WebSocketDisconnect:
        print("WebSocket disconnected")
    except Exception as e:
        print(f"WebSocket error: {e}")
    finally:
        if deepgram_connection:
            await stop_transcription(deepgram_connection)
        if call_sid:
            clear_conversation(call_sid)
        print("Cleanup complete")