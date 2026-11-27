
"""
Bujji v3 — LLM Client

Gemini API with:
  - Persistent conversation memory
  - Personality switching
  - Configurable API key and model
  - Structured JSON responses
  - Emotion and movement actions
  - Automatic retries
  - English / Hindi / Telugu / Hinglish support
"""

from __future__ import annotations

import json
import os
import time

from google import genai
from google.genai import types

from config import (
    GEMINI_API_KEY,
    GEMINI_MODEL,
    EMOTION_PRESETS,
    ALLOWED_ACTIONS,
    ACTIVE_PERSONALITY,
    PERSONALITIES,
    MAX_SEGMENTS,
)

from emotion_engine import validate_emotion, validate_actions


# ============================================================
# RESPONSE JSON SCHEMA
# ============================================================

_SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "segments": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {
                    "text": {
                        "type": "STRING"
                    },
                    "emotion": {
                        "type": "STRING",
                        "enum": list(EMOTION_PRESETS.keys())
                    },
                    "intensity": {
                        "type": "NUMBER"
                    },
                    "actions": {
                        "type": "ARRAY",
                        "items": {
                            "type": "STRING",
                            "enum": sorted(ALLOWED_ACTIONS)
                        }
                    },
                },
                "required": [
                    "text",
                    "emotion",
                    "intensity",
                    "actions",
                ],
            },
        }
    },
    "required": ["segments"],
}


# ============================================================
# GLOBAL STATE
# ============================================================

_client = None
_chat = None

_current_personality = ""
_current_model = ""
_current_api_key = ""


# ============================================================
# SYSTEM PROMPT
# ============================================================

def _get_system_prompt(personality_key: str) -> str:

    personality = PERSONALITIES.get(
        personality_key,
        PERSONALITIES["FRIEND"],
    )

    base = personality["system_prompt"]

    return (
        f"{base}\n\n"

        "RESPONSE FORMAT RULES:\n"

        f"- Split your response into 1-{MAX_SEGMENTS} natural sentence segments.\n"

        "- Each segment must contain:\n"
        "  text, emotion, intensity, actions.\n"

        "- Intensity must be between 0.0 and 1.0.\n"

        f"- Allowed emotions: {', '.join(EMOTION_PRESETS.keys())}\n"

        f"- Allowed actions: {', '.join(sorted(ALLOWED_ACTIONS))}\n"

        "- Never speak emotion or action names aloud.\n"

        "- Respond in the same language as the user.\n"

        "- Support English, Hindi, Telugu and Hinglish.\n"

        "- Keep responses natural and conversational.\n"

        "- Avoid unnecessarily long responses.\n"

        "- Use appropriate emotions and movements naturally.\n"
    )


# ============================================================
# CLIENT INITIALIZATION
# ============================================================

def _ensure_client(personality_key: str):

    global _client
    global _chat
    global _current_personality
    global _current_model
    global _current_api_key

    # Environment variables override config.py
    api_key = os.getenv(
        "GEMINI_API_KEY",
        GEMINI_API_KEY,
    )

    model = os.getenv(
        "GEMINI_MODEL",
        GEMINI_MODEL,
    )

    if not api_key:
        raise RuntimeError(
            "Gemini API key missing.\n"
            "Set GEMINI_API_KEY in config.py or environment."
        )

    # Recreate client if API key changes
    if _client is None or api_key != _current_api_key:

        _client = genai.Client(
            api_key=api_key,
        )

        _current_api_key = api_key

        # Client changed; chat must also be recreated
        _chat = None

    # Recreate chat if model/personality changes
    if (
        _chat is None
        or personality_key != _current_personality
        or model != _current_model
    ):

        _chat = _client.chats.create(
            model=model,

            config=types.GenerateContentConfig(
                system_instruction=_get_system_prompt(
                    personality_key
                ),

                response_mime_type="application/json",

                response_json_schema=_SCHEMA,

                temperature=0.75,
            ),
        )

        _current_personality = personality_key
        _current_model = model

        print(
            f"[LLM] Session initialized | "
            f"Personality: {personality_key} | "
            f"Model: {model}"
        )


# ============================================================
# GEMINI RESPONSE
# ============================================================

def call_llm(
    user_text: str,
    personality: str | None = None,
) -> dict:

    """
    Send user input to Gemini.

    Returns:
        {
            "segments": [
                {
                    "text": "...",
                    "emotion": "...",
                    "intensity": 0.5,
                    "actions": [...]
                }
            ]
        }
    """

    pkey = (
        personality
        or os.getenv(
            "BUJJI_PERSONALITY",
            ACTIVE_PERSONALITY,
        )
    ).upper()

    _ensure_client(pkey)

    last_exc = None

    for attempt in range(3):

        try:

            response = _chat.send_message(
                user_text
            )

            response_text = response.text

            if not response_text:
                raise ValueError(
                    "Gemini returned an empty response."
                )

            payload = json.loads(response_text)

            if not isinstance(payload, dict):
                raise ValueError(
                    "Gemini response is not a JSON object."
                )

            if "segments" not in payload:
                raise ValueError(
                    "Gemini response missing 'segments'."
                )

            return payload

        except Exception as exc:

            last_exc = exc

            wait = 2 ** attempt

            print(
                f"[LLM] Attempt {attempt + 1}/3 failed: "
                f"{exc}"
            )

            if attempt < 2:

                print(
                    f"[LLM] Retrying in {wait}s..."
                )

                time.sleep(wait)

    raise RuntimeError(
        f"Gemini failed after 3 attempts: {last_exc}"
    )


# ============================================================
# MOCK LLM
# ============================================================

def mock_llm(_: str) -> dict:

    """
    Offline mock response.
    Used with --mock-llm.
    """

    return {
        "segments": [

            {
                "text": "That sounds exciting!",
                "emotion": "EXCITED",
                "intensity": 0.85,
                "actions": ["QUICK_NOD"],
            },

            {
                "text": "Let me think how we can make it work.",
                "emotion": "THINKING",
                "intensity": 0.55,
                "actions": ["LOOK_UP"],
            },

            {
                "text": "I think we should absolutely go for it.",
                "emotion": "DETERMINED",
                "intensity": 0.8,
                "actions": ["SLOW_NOD"],
            },
        ]
    }


# ============================================================
# RESET CONVERSATION
# ============================================================

def reset_conversation(
    personality: str | None = None,
):

    global _chat
    global _current_personality
    global _current_model

    _chat = None

    _current_personality = ""
    _current_model = ""

    print("[LLM] Conversation history reset.")

    if personality:

        _ensure_client(
            personality.upper()
        )
