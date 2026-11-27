"""
Bujji v3 — Voice Input

Supports:
- Telugu
- English
- Hindi

Automatically detects the spoken language using Faster Whisper.
"""

from __future__ import annotations

import sys
import numpy as np
import sounddevice as sd

from faster_whisper import WhisperModel

from config import (
    SAMPLE_RATE,
    RECORD_CHANNELS,
    WHISPER_MODEL,
    WHISPER_DEVICE,
    WHISPER_COMPUTE,
    STT_LANGUAGE,
)


_model: WhisperModel | None = None


# ─────────────────────────────────────────────
# WHISPER MODEL
# ─────────────────────────────────────────────

def get_model() -> WhisperModel:
    global _model

    if _model is None:

        print(
            f"[STT] Loading Whisper '{WHISPER_MODEL}' "
            f"({WHISPER_DEVICE}/{WHISPER_COMPUTE})..."
        )

        _model = WhisperModel(
            WHISPER_MODEL,
            device=WHISPER_DEVICE,
            compute_type=WHISPER_COMPUTE,
        )

        print("[STT] Ready.")

    return _model


# ─────────────────────────────────────────────
# AUDIO DEVICES
# ─────────────────────────────────────────────

def list_audio_devices() -> None:
    """List available recording devices."""

    print("\n[Audio Input Devices]")

    for i, device in enumerate(sd.query_devices()):

        if device["max_input_channels"] > 0:

            print(
                f"  [{i:2d}] {device['name']} "
                f"(channels: {device['max_input_channels']})"
            )

    print()


# ─────────────────────────────────────────────
# RECORD AUDIO
# ─────────────────────────────────────────────

def record_audio(
    device: int | None = None,
) -> np.ndarray | None:

    """
    Record microphone audio until Enter is pressed.

    device=None → Windows default microphone.
    Returns float32 mono audio.
    """

    input("\n🎤 Press ENTER to speak...")

    print("   Recording... press ENTER again to stop.")

    chunks: list[np.ndarray] = []

    def callback(indata, frames, time_info, status):

        if status:
            print(f"[MIC] {status}", file=sys.stderr)

        chunks.append(indata.copy())

    try:

        with sd.InputStream(
            samplerate=SAMPLE_RATE,
            channels=RECORD_CHANNELS,
            dtype="float32",
            device=device,
            callback=callback,
        ):

            input()

    except sd.PortAudioError as exc:

        print(f"[STT] Microphone error: {exc}")
        return None

    if not chunks:
        return None

    audio = np.concatenate(chunks, axis=0)

    # Convert to mono
    audio = audio.reshape(-1)

    return audio.astype(np.float32)


# ─────────────────────────────────────────────
# TRANSCRIPTION
# ─────────────────────────────────────────────

def transcribe(
    audio: np.ndarray | None,
) -> str:

    """
    Automatically detect and transcribe:

    Telugu → తెలుగు
    Hindi  → हिंदी
    English → English

    No manual language selection required.
    """

    if audio is None:
        return ""

    # Ignore recordings shorter than 0.3 seconds
    if len(audio) < SAMPLE_RATE * 0.3:
        return ""

    model = get_model()

    try:

        segments, info = model.transcribe(
            audio,

            # Automatic language detection
            language=STT_LANGUAGE,

            # Transcribe in original spoken language
            task="transcribe",

            # Better accuracy
            beam_size=5,

            # Remove silence
            vad_filter=True,

            vad_parameters={
                "min_silence_duration_ms": 500,
            },
        )

        text = " ".join(
            segment.text.strip()
            for segment in segments
        ).strip()

        if text:

            print(
                f"\n[STT] Language: {info.language} "
                f"({info.language_probability:.2f})"
            )

            print(f"[STT] Recognized: {text}")

        return text

    except Exception as exc:

        print(f"[STT] Transcription error: {exc}")
        return ""