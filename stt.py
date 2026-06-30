import os
import asyncio
from deepgram import Deepgram
from dotenv import load_dotenv

load_dotenv(dotenv_path=r"E:\property_ai\.env")

DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY")

def get_deepgram_client():
    return Deepgram(DEEPGRAM_API_KEY)

async def start_transcription(deepgram_client, on_transcript):
    
    for attempt in range(3):
        try:
            deepgram_live = await deepgram_client.transcription.live({
                "model": "nova-2",
                "language": "en-IN",
                "smart_format": True,
                "interim_results": True,
                "endpointing": 800,
                "punctuate": True,
                "encoding": "mulaw",
                "sample_rate": 8000,
                "channels": 1,
            })

            async def on_message(result):
                try:
                    if not isinstance(result, dict):
                        return
                    
                    if result.get("type") != "Results":
                        return

                    channel = result.get("channel", {})
                    alternatives = channel.get("alternatives", [])
                    
                    if not alternatives:
                        return
                    
                    transcript = alternatives[0].get("transcript", "")
                    is_final = result.get("is_final", False)

                    print(f"Transcript received: '{transcript}' | Final: {is_final}")

                    if transcript.strip() and is_final:
                        print(f"Caller said: {transcript}")
                        await on_transcript(transcript)

                except Exception as e:
                    print(f"Transcript error: {e}")

            async def on_error(error):
                print(f"Deepgram error: {error}")

            deepgram_live.registerHandler(
                deepgram_live.event.TRANSCRIPT_RECEIVED,
                on_message
            )
            deepgram_live.registerHandler(
                deepgram_live.event.ERROR,
                on_error
            )

            await asyncio.sleep(1)
            print(f"Deepgram connected on attempt {attempt + 1}")
            return deepgram_live

        except Exception as e:
            print(f"Deepgram attempt {attempt + 1} failed: {e}")
            await asyncio.sleep(1)
    
    print("Deepgram failed all attempts")
    return None

async def send_audio(connection, audio_chunk):
    try:
        connection.send(audio_chunk)
    except Exception as e:
        print(f"Audio send error: {e}")

async def stop_transcription(connection):
    try:
        await connection.finish()
    except Exception as e:
        print(f"Deepgram cleanup (safe to ignore): {e}")