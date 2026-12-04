import re
import json
import time
from google import genai
from google.genai.errors import ServerError, APIError
from youtube_transcript_api import YouTubeTranscriptApi
from dotenv import load_dotenv

load_dotenv()
client = genai.Client()

FALLBACK_MODELS = [
    "gemini-4-hydrogen",
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
    "gemini-4-argon"
]


def _extract_json(raw_text):
    """Safely extracts JSON even if Gemini wraps it in ```json ... ``` blocks."""
    if not raw_text:
        return None
    cleaned = raw_text.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    match = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if match:
        cleaned = match.group(0)
    return json.loads(cleaned)


def _ask_gemini(prompt, json_mode=False):
    config = {"response_mime_type": "application/json"} if json_mode else None
    for model_name in FALLBACK_MODELS:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=prompt,
                config=config
            )
            return response.text
        except (ServerError, APIError) as e:
            print(f"{model_name} busy ({e.code}). Trying fallback...")
            time.sleep(0.5)
    return ""


def extract_video_id(url):
    match = re.search(r"(?:v=|\/)([0-9A-Za-z_-]{11})", url)
    return match.group(1) if match else None


def fetch_youtube_transcript(video_id):
    """Fetches YouTube captions (English, Hindi, or Gujarati)."""
    ytt = YouTubeTranscriptApi()
    if hasattr(ytt, "fetch"):
        fetched = ytt.fetch(video_id, languages=["en", "hi", "gu"])
        return " ".join(seg.text for seg in fetched)
    else:
        data = YouTubeTranscriptApi.get_transcript(video_id, languages=["en", "hi", "gu"])
        return " ".join(item["text"] for item in data)


def get_recipe_steps(user_input):
    """Returns a strictly ordered JSON dict with dish name, ingredients, and steps."""
    video_id = extract_video_id(user_input)
    if video_id:
        try:
            transcript = fetch_youtube_transcript(video_id)
            source_instruction = f"Convert this YouTube cooking video transcript into a clear English recipe:\n{transcript[:12000]}"
        except Exception as e:
            return {"error": f"Could not fetch captions from that video ({e})."}
    else:
        source_instruction = f"""
        My mom in Gujarat, India wants to cook '{user_input}'.
        Note: This came from speech-to-text (which may be in English, Gujarati script, or phonetic typos).
        Automatically resolve phonetic lookalikes into real Indian/Gujarati dishes—for example:
        - 'on you' / 'and you' / 'undiyu' -> Undhiyu
        - 'hand who' / 'and wo' / 'handva' -> Handvo
        - 'chole' / 'holy' / 'choley' -> Chhole Masala
        Translate any Gujarati dish name into clear English for the recipe steps.
        """

    prompt = f"""
    {source_instruction}

    Return ONLY valid JSON with this exact structure and strict chronological order:
    {{
      "dish": "Corrected Dish Name",
      "ingredients": [
        "1 cup flour",
        "2 tablespoons oil"
      ],
      "steps": [
        "First single-sentence cooking instruction.",
        "Second single-sentence cooking instruction."
      ]
    }}
    Keep every step short, clear, and easy to hear aloud. Do not put step numbers inside the strings.
    """
    raw_json = _ask_gemini(prompt, json_mode=True)
    try:
        parsed = _extract_json(raw_json)
        if parsed and "steps" in parsed:
            return parsed
        return {"error": "Could not parse the recipe format."}
    except Exception as e:
        print(f"JSON Parse Debug: {raw_json[:300]} | Error: {e}")
        return {"error": "Could not parse the recipe format."}


def route_voice_command(user_speech, current_step, full_recipe):
    """AI Agent: Decides if Mom wants to navigate, manage a timer, or ask a cooking question."""
    # 1. Close app ONLY when explicitly asked (never on the single word "stop")
    if any(w in user_speech for w in ["close app", "exit app", "quit", "exit", "goodbye"]):
        return {"intent": "stop"}

    # 2. Cancel timer on "stop", "stop timer", "cancel timer", etc.
    if any(w in user_speech for w in ["cancel timer", "stop timer", "stop the timer", "clear timer", "delete timer"]) or user_speech.strip() in ["stop", "cancel"]:
        return {"intent": "cancel_timer"}

    # 3. Fast local navigation shortcuts (0ms latency)
    if any(w in user_speech for w in ["next", "text", "done", "continue", "forward"]):
        return {"intent": "next"}
    if any(w in user_speech for w in ["repeat", "again", "pardon", "receipt", "say that"]):
        return {"intent": "repeat"}
    if any(w in user_speech for w in [
        "back", "bag", "pack", "black", "buck", "bat", "beck", "bad", "bank", "bike", "previous", "before"
    ]):
        return {"intent": "back"}

    # 4. Complex requests (starting new timers or mid-recipe Q&A)
    prompt = f"""
    You are a smart kitchen voice agent. Analyze what Mom just said: "{user_speech}"
    Current recipe step: "{current_step}"
    Full recipe context: "{full_recipe[:3000]}"

    Return ONLY valid JSON matching one of these schemas:
    1. Start a timer: {{"intent": "timer", "minutes": <number>, "label": "<short label>"}}
    2. Cancel/stop a timer: {{"intent": "cancel_timer"}}
    3. Move steps: {{"intent": "next" | "back" | "repeat"}}
    4. Cooking question: {{"intent": "qa", "answer": "<short 1-2 sentence spoken answer>"}}
    """
    raw_json = _ask_gemini(prompt, json_mode=True)
    try:
        parsed = _extract_json(raw_json)
        return parsed if parsed else {"intent": "unknown"}
    except Exception:
        return {"intent": "unknown"}
