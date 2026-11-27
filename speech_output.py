"""
Bujji v3 — Speech Output

Synthesises speech using edge-tts, saves MP3 files with unique names,
measures audio duration, and plays segments sequentially using pygame.
"""

from __future__ import annotations

import asyncio
import uuid
from pathlib import Path

from config import TTS_VOICE, AUDIO_CACHE_DIR


_pygame_ready = False


# ─────────────────────────────────────────────
# PYGAME INITIALIZATION
# ─────────────────────────────────────────────

def _init_pygame() -> None:
    global _pygame_ready

    if _pygame_ready:
        return

    import pygame

    pygame.mixer.pre_init(
        frequency=44100,
        size=-16,
        channels=2,
        buffer=512,
    )

    pygame.mixer.init()
    _pygame_ready = True


# ─────────────────────────────────────────────
# AUDIO DURATION
# ─────────────────────────────────────────────

def _get_duration(path: str, text: str = "") -> float:
    """Get MP3 duration. Falls back to text-based estimation."""

    try:
        from mutagen.mp3 import MP3

        duration = MP3(path).info.length

        if duration > 0:
            return duration

    except Exception:
        pass

    # Estimate speech duration
    words = len(text.split()) if text else 10

    # Average speech rate: approximately 130 words/minute
    return max(0.5, words / 130 * 60)


# ─────────────────────────────────────────────
# TTS SYNTHESIS
# ─────────────────────────────────────────────

async def _synthesize_one(
    text: str,
    path: Path,
    voice: str,
) -> None:

    import edge_tts

    communicator = edge_tts.Communicate(
        text=text,
        voice=voice,
    )

    await communicator.save(str(path))


async def _synthesize_all(
    segments: list[dict],
    voice: str,
) -> list[dict]:
    """
    Synthesise segments sequentially.

    Each response gets unique filenames to prevent Windows
    file-locking and overwrite conflicts.
    """

    folder = Path(AUDIO_CACHE_DIR)
    folder.mkdir(parents=True, exist_ok=True)

    session_id = uuid.uuid4().hex[:10]

    result = []

    for i, segment in enumerate(segments, start=1):

        filename = f"{session_id}_seg_{i}.mp3"
        path = folder / filename

        try:

            await _synthesize_one(
                segment["text"],
                path,
                voice,
            )

            duration = _get_duration(
                str(path),
                segment["text"],
            )

            result.append({
                "path": str(path),
                "duration": duration,
                "segment": segment,
            })

            print(
                f"  [TTS] Segment {i}: "
                f"{duration:.2f}s — "
                f"{segment['text'][:60]}"
            )

        except Exception as e:

            # Remove incomplete file if synthesis failed
            try:
                if path.exists():
                    path.unlink()
            except OSError:
                pass

            raise RuntimeError(
                f"TTS failed for segment {i}: {e}"
            ) from e

    return result


# ─────────────────────────────────────────────
# SYNCHRONOUS WRAPPER
# ─────────────────────────────────────────────

def synthesize_segments_sync(
    segments: list[dict],
    voice: str = TTS_VOICE,
) -> list[dict]:

    """Blocking wrapper for async TTS synthesis."""

    return asyncio.run(
        _synthesize_all(segments, voice)
    )


# ─────────────────────────────────────────────
# AUDIO PLAYBACK
# ─────────────────────────────────────────────

def play_audio_file(path: str) -> None:
    """
    Play one MP3 synchronously.

    Blocks until playback completes so the movement scheduler
    can synchronise servo actions with the speech duration.
    """

    import pygame

    _init_pygame()

    try:

        pygame.mixer.music.load(path)
        pygame.mixer.music.play()

        clock = pygame.time.Clock()

        while pygame.mixer.music.get_busy():
            clock.tick(30)

    finally:

        # Release the MP3 file handle on Windows
        try:
            pygame.mixer.music.stop()
            pygame.mixer.music.unload()
        except Exception:
            pass


# ─────────────────────────────────────────────
# SHUTDOWN
# ─────────────────────────────────────────────

def shutdown_audio() -> None:
    """Release pygame audio resources."""

    global _pygame_ready

    if not _pygame_ready:
        return

    try:
        import pygame

        pygame.mixer.music.stop()
        pygame.mixer.music.unload()
        pygame.mixer.quit()

    except Exception:
        pass

    _pygame_ready = False