"""
Bujji v3 — Response Validation
Validates and normalises LLM JSON output.
Invalid labels fall back to safe defaults; never crashes the pipeline.
"""

import math
import re

from config import EMOTION_PRESETS, MAX_SEGMENTS
from emotion_engine import (
    validate_emotion,
    validate_actions,
    get_default_actions,
)


POSE_REQUEST_ACTION = "SWEEP_RIGHT_TILT"


def _is_pose_request(user_text: str | None) -> bool:
    """Recognize explicit requests to pose, including common phrasing."""
    if not user_text:
        return False

    return bool(re.search(r"\b(?:pose|posing|poses)\b", user_text, re.IGNORECASE))


def validate_and_normalize(
    payload: dict,
    user_text: str | None = None,
) -> list[dict]:
    """
    Sanitise raw LLM JSON into clean segment objects.

    Each output segment contains:
    text, emotion, intensity, actions, pose, led, speed, description.
    """

    if not isinstance(payload, dict):
        raise ValueError("LLM response must be a dictionary.")

    raw = payload.get("segments", [])

    if not isinstance(raw, list):
        raise ValueError("'segments' must be a list.")

    cleaned = []
    pose_request = _is_pose_request(user_text)

    for item in raw[:MAX_SEGMENTS]:

        if not isinstance(item, dict):
            continue

        # Validate speech text
        text = str(item.get("text", "")).strip()

        if not text:
            continue

        # Prevent excessively long segments
        text = text[:2000]

        # Validate emotion
        emotion = validate_emotion(
            str(item.get("emotion", "NEUTRAL"))
        )

        # Validate intensity
        try:
            intensity = float(item.get("intensity", 0.5))

            if not math.isfinite(intensity):
                intensity = 0.5

            intensity = max(0.0, min(1.0, intensity))

        except (TypeError, ValueError):
            intensity = 0.5

        # Validate actions
        actions = item.get("actions", [])

        if not isinstance(actions, list):
            actions = []

        actions = validate_actions(actions)

        if not actions:
            actions = get_default_actions(emotion)

        # Explicit pose requests should trigger the dedicated pose action.
        if pose_request and POSE_REQUEST_ACTION not in actions:
            actions = actions[:2] + [POSE_REQUEST_ACTION]

        # Get emotion preset
        preset = EMOTION_PRESETS.get(
            emotion,
            EMOTION_PRESETS.get("NEUTRAL")
        )

        if preset is None:
            raise ValueError("NEUTRAL emotion preset is missing.")

        cleaned.append({
            "text": text,
            "emotion": emotion,
            "intensity": intensity,
            "actions": actions,
            "pose": preset["pose"],
            "led": preset["led"],
            "speed": preset["speed"],
            "description": preset["description"],
        })

    if not cleaned:
        raise ValueError("No usable speech segments in LLM response.")

    return cleaned
