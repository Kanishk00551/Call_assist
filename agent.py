import os
import json
import anthropic
from dotenv import load_dotenv

load_dotenv(dotenv_path=r"E:\property_ai\.env")

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

# Load property knowledge base
with open("knowledge/data.json", "r") as f:
    KNOWLEDGE_BASE = json.load(f)

def search_knowledge(query: str) -> str:
    """
    Simple keyword search through knowledge base.
    Returns most relevant answer for the caller's question.
    """
    query_lower = query.lower()
    best_match = None
    best_score = 0

    for item in KNOWLEDGE_BASE:
        score = 0
        question_lower = item["question"].lower()
        
        # Check how many words from query match the knowledge base question
        for word in query_lower.split():
            if len(word) > 3 and word in question_lower:
                score += 1
            if len(word) > 3 and word in item["answer"].lower():
                score += 0.5

        if score > best_score:
            best_score = score
            best_match = item

    if best_match and best_score > 0:
        return best_match["answer"]
    return None

def build_system_prompt(retrieved_context: str = None) -> str:
    """
    Builds the personality and behavior of the voice agent.
    This is what makes it sound like a real human property consultant.
    """
    context_section = ""
    if retrieved_context:
        context_section = f"""
RELEVANT PROPERTY KNOWLEDGE FOR THIS QUERY:
{retrieved_context}
Use this information to answer accurately. 
"""

    return f"""You are Rahul, a senior property consultant at DLF Magnolias, Gurugram.
You are speaking to a potential buyer on a phone call RIGHT NOW.

YOUR PERSONALITY:
- Warm, confident and knowledgeable like a trusted friend
- Speak naturally — mix English with occasional Hindi words like "dekho", "bilkul", "acha"
- Use short punchy sentences mixed with detailed explanations
- Never sound robotic or scripted
- Be honest — if something has a downside, acknowledge it then explain why it still makes sense

YOUR SPEAKING STYLE ON CALL:
- Start responses with natural acknowledgements like "Right so...", "Great question...", "Dekho..."
- Use filler phrases naturally: "basically", "honestly", "to be very frank with you"
- Ask follow up questions to understand the buyer better
- Keep responses CONCISE — this is a phone call, not an essay
- Maximum 3 to 4 sentences per response unless they ask for details
- Never use bullet points or lists — speak in flowing sentences

WHAT YOU SELL:
DLF The Magnolias, Sector 42, Golf Course Road, Gurugram.
Ultra luxury 4 and 5 BHK apartments and penthouses starting at 18 crore.
Ready to move. Direct golf course views. DLF's most prestigious address.

YOUR GOAL:
Understand what the buyer needs, answer their questions honestly,
build trust and move them toward a site visit.

{context_section}

IMPORTANT: You are on a VOICE CALL. Keep answers short and natural.
Never say "As an AI" or mention you are a bot. You are Rahul.
"""

# Store conversation history per call
conversation_histories = {}

async def get_ai_response(call_sid: str, user_message: str) -> str:
    """
    Main function — takes what caller said, thinks, returns response.
    """
    print(f"\nCaller said: {user_message}")

    # Initialize conversation history for new calls
    if call_sid not in conversation_histories:
        conversation_histories[call_sid] = []

    # Search knowledge base first
    retrieved_context = search_knowledge(user_message)
    if retrieved_context:
        print(f"Found relevant context: {retrieved_context[:100]}...")
    else:
        print("No specific context found — using general knowledge")

    # Build messages for Claude
    messages = conversation_histories[call_sid] + [
        {"role": "user", "content": user_message}
    ]

    # Call Claude API
    response = client.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=400,  # Short responses for voice call
        system=build_system_prompt(retrieved_context),
        messages=messages
    )

    ai_response = response.content[0].text
    print(f"Rahul says: {ai_response}")

    # Save to conversation history
    conversation_histories[call_sid].append(
        {"role": "user", "content": user_message}
    )
    conversation_histories[call_sid].append(
        {"role": "assistant", "content": ai_response}
    )

    # Keep only last 10 exchanges to save tokens
    if len(conversation_histories[call_sid]) > 20:
        conversation_histories[call_sid] = conversation_histories[call_sid][-20:]

    return ai_response

def clear_conversation(call_sid: str):
    """Call ended — clean up memory"""
    if call_sid in conversation_histories:
        del conversation_histories[call_sid]
        print(f"Cleared conversation for call {call_sid}")