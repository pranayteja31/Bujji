"""
Bujji v3 — Wi-Fi Movement Scheduler

Synchronizes head movement and single-color LED with speech.

Hardware:
    PAN + TILT + Single LED

Movement occurs only during:
    1. Gemini processing (thinking)
    2. Speech playback (emotional reactions)

LED:
    ON  → While speaking
    OFF → After response finishes

After processing:
    Head returns to center.
    LED turns OFF.
    All scheduled movement stops.
"""

from __future__ import annotations

import threading

from config import EMOTION_PRESETS, THINKING_ACTIONS
from emotion_engine import get_default_actions, validate_actions


# ==================================================
# SAFETY RESET
# ==================================================

def _reset_bujji(link):
    """Return Bujji to stationary neutral state."""

    try:
        link.action("CENTER")
        link.led(0, 0)
        link.idle()

    except Exception as exc:
        print(f"[Scheduler] Reset failed: {exc}")


# ==================================================
# ACTION SCHEDULING
# ==================================================

def _distribute_actions(
    actions,
    duration,
    link,
    delay=0.05,
):
    """Schedule movements during speech."""

    timers = []

    if not actions or duration < 0.4:
        return timers, threading.Event()

    cancel_event = threading.Event()

    n = len(actions)

    start = duration * 0.20 + delay
    end = duration * 0.80 + delay

    if n == 1:
        offsets = [(start + end) / 2]
    else:
        offsets = [
            start + i * (end - start) / (n - 1)
            for i in range(n)
        ]

    def execute_action(action):

        if cancel_event.is_set():
            return

        link.action(action)

    for offset, action in zip(offsets, actions):

        timer = threading.Timer(
            max(0.0, offset),
            execute_action,
            args=(action,),
        )

        timer.daemon = True
        timer.start()

        timers.append(timer)

    return timers, cancel_event


def _stop_scheduled_actions(timers, cancel_event):
    """Cancel pending movements and wait for active actions."""

    cancel_event.set()

    for timer in timers:
        timer.cancel()

    for timer in timers:
        if timer.is_alive():
            timer.join()


# ==================================================
# SPEECH RESPONSE EXECUTION
# ==================================================

def execute_response(
    audio_items,
    link,
    on_segment_start=None,
):
    """
    Execute response segments.

    LED stays ON across the entire response,
    including gaps between speech segments.

    Sequence:
        1. Apply emotion pose
        2. Turn single LED ON
        3. Schedule movements
        4. Play audio
        5. Stop scheduled movements
        6. Repeat
        7. Center head and turn LED OFF
    """

    from speech_output import play_audio_file

    try:

        # Turn LED ON before speech starts
        if audio_items:
            link.led(1, 1)

        for idx, item in enumerate(audio_items):

            segment = item["segment"]
            duration = item["duration"]
            audio_path = item["path"]

            emotion = segment.get("emotion", "NEUTRAL")

            preset = EMOTION_PRESETS.get(
                emotion,
                EMOTION_PRESETS["NEUTRAL"],
            )

            pan, tilt, _roll = preset["pose"]

            actions = (
                validate_actions(segment.get("actions"))
                or get_default_actions(emotion)
            )

            timers = []
            cancel_event = threading.Event()

            try:

                # --------------------------------------
                # 1. Apply emotional pose
                # --------------------------------------

                link.pose(pan, tilt)

                # Single-color LED ON
                link.led(1, 1)

                # --------------------------------------
                # 2. Schedule movements
                # --------------------------------------

                timers, cancel_event = _distribute_actions(
                    actions,
                    duration,
                    link,
                    delay=0.05,
                )

                # --------------------------------------
                # 3. Notify UI
                # --------------------------------------

                if on_segment_start:
                    on_segment_start(idx, segment)

                # --------------------------------------
                # 4. Play speech
                # --------------------------------------

                play_audio_file(audio_path)

            finally:

                # --------------------------------------
                # 5. Stop scheduled movements
                # --------------------------------------

                _stop_scheduled_actions(
                    timers,
                    cancel_event,
                )

        # LED remains ON until entire response ends

    finally:

        # ------------------------------------------
        # Response completed → LED OFF
        # ------------------------------------------

        _reset_bujji(link)


# ==================================================
# THINKING ANIMATION
# ==================================================

def thinking_loop(link, stop_event):
    """Thinking movements while Gemini processes."""

    preset = EMOTION_PRESETS["THINKING"]

    pan, tilt, _roll = preset["pose"]

    try:

        link.pose(pan, tilt)

        # LED OFF while thinking
        link.led(0, 0)

        actions = list(THINKING_ACTIONS)

        if not actions:
            return

        idx = 0

        while not stop_event.is_set():

            action = actions[idx % len(actions)]

            link.action(action)

            idx += 1

            if stop_event.wait(1.5):
                break

    finally:

        _reset_bujji(link)