
"""
Bujji v3 — Emotion Engine

Pure lookup:
    Emotion label -> hardware preset + default action sequence.

No ML prediction here. Gemini selects the emotion;
this module validates and maps it.
"""

from config import EMOTION_PRESETS, ALLOWED_ACTIONS, THINKING_ACTIONS


# --------------------------------------------------
# Default action sequence per emotion
# Used when Gemini provides no actions.
# --------------------------------------------------

_DEFAULT_ACTIONS: dict[str, list[str]] = {
    "NEUTRAL": [],
    "HAPPY": ["SLOW_NOD"],
    "EXCITED": ["QUICK_NOD", "TILT_LEFT"],
    "SAD": ["LOOK_DOWN"],
    "THINKING": ["LOOK_UP", "SMALL_IDLE"],
    "CURIOUS": ["TILT_LEFT", "LOOK_LEFT"],
    "SURPRISED": ["ALERT"],
    "SERIOUS": ["SLOW_NOD"],
    "WARM": ["SLOW_NOD"],
    "CONFUSED": ["TILT_RIGHT", "SHAKE_HEAD"],
    "DETERMINED": ["SLOW_NOD"],
}


# --------------------------------------------------
# Emotion preset lookup
# --------------------------------------------------

def get_emotion_preset(emotion: str) -> dict:
    """Return emotion preset, falling back to NEUTRAL."""

    emotion = str(emotion or "NEUTRAL").upper().strip()

    return EMOTION_PRESETS.get(
        emotion,
        EMOTION_PRESETS["NEUTRAL"]
    )


# --------------------------------------------------
# Default actions
# --------------------------------------------------

def get_default_actions(emotion: str) -> list[str]:
    """Return default actions for an emotion."""

    emotion = str(emotion or "NEUTRAL").upper().strip()

    return list(
        _DEFAULT_ACTIONS.get(emotion, [])
    )


# --------------------------------------------------
# Emotion validation
# --------------------------------------------------

def validate_emotion(emotion: str) -> str:
    """Return valid emotion or NEUTRAL."""

    emotion = str(emotion or "NEUTRAL").upper().strip()

    if emotion in EMOTION_PRESETS:
        return emotion

    return "NEUTRAL"


# --------------------------------------------------
# Action validation
# --------------------------------------------------

def validate_actions(actions: list) -> list[str]:
    """
    Filter actions against ALLOWED_ACTIONS.

    - Converts to uppercase
    - Removes duplicates
    - Ignores invalid actions
    - Maximum 3 actions
    """

    if not isinstance(actions, (list, tuple)):
        return []

    seen = set()
    valid_actions = []

    for action in actions:

        action = str(action).upper().strip()

        if not action:
            continue

        if action not in ALLOWED_ACTIONS:
            continue

        if action in seen:
            continue

        seen.add(action)
        valid_actions.append(action)

        if len(valid_actions) >= 3:
            break

    return valid_actions


# --------------------------------------------------
# Thinking animation
# --------------------------------------------------

def thinking_sequence() -> list[str]:
    """Return actions used during Gemini processing."""

    return list(THINKING_ACTIONS)
