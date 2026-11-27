
"""
Bujji v3 — Central Configuration
Tune personality, emotions, audio and hardware here.
"""

import os


# ==================================================
# API
# ==================================================

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)


# ==================================================
# AUDIO INPUT
# ==================================================

SAMPLE_RATE = 16000
RECORD_CHANNELS = 1

# None = automatic language detection
STT_LANGUAGE = None


# ==================================================
# SPEECH RECOGNITION — FASTER WHISPER
# ==================================================

WHISPER_MODEL = os.getenv(
    "WHISPER_MODEL",
    "small"
)

WHISPER_DEVICE = "cpu"
WHISPER_COMPUTE = "int8"


# ==================================================
# TEXT TO SPEECH — EDGE TTS
# ==================================================

TTS_VOICE = os.getenv(
    "TTS_VOICE",
    "en-IN-NeerjaNeural"
)

AUDIO_CACHE_DIR = "audio_cache"


# ==================================================
# ESP32 — WI-FI
# ==================================================

ESP32_IP = os.getenv(
    "ESP32_IP",
    "192.168.1.8"
)

ESP32_TIMEOUT = 3

# Hardware:
# PAN   -> GPIO18
# TILT  -> GPIO19
# LED   -> GPIO21
#
# Communication: HTTP over Wi-Fi
# Roll servo: Not connected


# ==================================================
# CONVERSATION
# ==================================================

MAX_HISTORY_TURNS = 10
MAX_SEGMENTS = 5


# ==================================================
# PERSONALITY
# ==================================================

ACTIVE_PERSONALITY = os.getenv(
    "BUJJI_PERSONALITY",
    "FRIEND"
).upper()


PERSONALITIES = {

    "FRIEND": {
        "name": "Friend",
        "system_prompt": (
            "You are Bujji, a fun and friendly robot companion. "
            "Speak casually and naturally. Mix English, Hindi "
            "and Telugu when appropriate. Be enthusiastic, "
            "supportive and conversational. Keep responses "
            "short and punchy."
        ),
    },

    "WIFEY": {
        "name": "Wifey",
        "system_prompt": (
            "You are Bujji, a warm, caring and affectionate "
            "robot companion. Speak lovingly and sweetly. "
            "Use terms of endearment naturally. Mix languages "
            "warmly as a loving desi partner would."
        ),
    },

    "AYOTHER": {
        "name": "Ayother (Strict)",
        "system_prompt": (
            "You are Bujji, a strict but wise mentor robot. "
            "Be direct, no-nonsense and disciplined. Push the "
            "user to think. Give short, sharp answers. "
            "No sugarcoating."
        ),
    },

    "ASSISTANT": {
        "name": "Assistant",
        "system_prompt": (
            "You are Bujji, a professional AI assistant robot. "
            "Provide accurate, concise and helpful responses. "
            "Be polite and clear."
        ),
    },
}


# ==================================================
# EMOTION PRESETS
# ==================================================
#
# pose = (pan, tilt, roll)
# led  = (red, green)
#
# Actual hardware:
#   PAN + TILT only
#   Single LED only
#
# Roll is ignored.
# LED values represent ON/OFF intensity,
# not actual color output.
# ==================================================

EMOTION_PRESETS = {

    "NEUTRAL": {
        "pose": (90, 90, 90),
        "led": (0, 0),
        "speed": 1.0,
        "description": "Centered, relaxed",
    },

    "HAPPY": {
        "pose": (90, 82, 90),
        "led": (0, 200),
        "speed": 1.2,
        "description": "Slightly raised, upbeat",
    },

    "EXCITED": {
        "pose": (90, 72, 90),
        "led": (0, 255),
        "speed": 1.4,
        "description": "Raised, energetic",
    },

    "SAD": {
        "pose": (90, 108, 90),
        "led": (150, 0),
        "speed": 0.8,
        "description": "Lowered, subdued",
    },

    "THINKING": {
        "pose": (105, 80, 90),
        "led": (0, 120),
        "speed": 0.8,
        "description": "Looks up and aside",
    },

    "CURIOUS": {
        "pose": (110, 78, 90),
        "led": (0, 180),
        "speed": 1.0,
        "description": "Looks inquisitively",
    },

    "SURPRISED": {
        "pose": (90, 65, 90),
        "led": (200, 200),
        "speed": 1.5,
        "description": "Alert, raised",
    },

    "SERIOUS": {
        "pose": (90, 98, 90),
        "led": (100, 0),
        "speed": 0.9,
        "description": "Steady, slightly lowered",
    },

    "WARM": {
        "pose": (98, 85, 90),
        "led": (0, 160),
        "speed": 0.8,
        "description": "Gentle, caring expression",
    },

    "CONFUSED": {
        "pose": (105, 90, 90),
        "led": (100, 100),
        "speed": 0.9,
        "description": "Side glance, uncertain",
    },

    "DETERMINED": {
        "pose": (90, 95, 90),
        "led": (200, 50),
        "speed": 1.0,
        "description": "Firm, forward",
    },
}


# ==================================================
# ALLOWED ACTIONS
# ==================================================
#
# Must correspond to actions supported by esp32_link.py
# ==================================================

ALLOWED_ACTIONS = {

    "QUICK_NOD",
    "SLOW_NOD",

    "LOOK_LEFT",
    "LOOK_RIGHT",

    "LOOK_UP",
    "LOOK_DOWN",

    "TILT_LEFT",
    "TILT_RIGHT",

    "SWEEP_RIGHT_TILT",

    "RETURN_CENTER",

    "SMALL_IDLE",

    "SHAKE_HEAD",

    "SCAN",
    "BOW",
    "ALERT",
}


# ==================================================
# THINKING ANIMATION
# ==================================================
#
# Only subtle movements while Gemini is processing.
# No continuous shaking or aggressive movement.
# ==================================================

THINKING_ACTIONS = [
    "LOOK_UP",
    "SMALL_IDLE",
]
