"""
Bujji v3 — Terminal Display
Colourful terminal output for debugging without physical hardware.
"""
from config import EMOTION_PRESETS, ACTIVE_PERSONALITY, PERSONALITIES

# ANSI colour codes — degrade gracefully on terminals that don't support them
_R  = "\033[91m"
_G  = "\033[92m"
_Y  = "\033[93m"
_C  = "\033[96m"
_B  = "\033[94m"
_W  = "\033[97m"
_DIM = "\033[2m"
_RST = "\033[0m"


def _c(code: str, text: str) -> str:
    return f"{code}{text}{_RST}"


def print_header(personality: str = ACTIVE_PERSONALITY) -> None:
    name = PERSONALITIES.get(personality, {}).get("name", personality)
    print(_c(_C, "\n" + "═" * 65))
    print(_c(_C, f"  🤖  B U J J I  v3   —   Personality: {_c(_Y, name)}"))
    print(_c(_C, "═" * 65))


def show_listening() -> None:
    print(_c(_G, "\n👂 Listening…"))


def show_thinking() -> None:
    print(_c(_Y, "🧠 Thinking…"))


def show_synthesising() -> None:
    print(_c(_DIM, "🔊 Synthesising speech…"))


def show_segments(segments: list[dict]) -> None:
    print("\n" + _c(_B, "─" * 65))
    print(_c(_B, " RESPONSE PLAN"))
    print(_c(_B, "─" * 65))
    for i, seg in enumerate(segments, 1):
        emotion   = seg["emotion"]
        pose      = seg["pose"]
        intensity = seg["intensity"]
        bar = "█" * round(intensity * 10) + "░" * (10 - round(intensity * 10))
        led_r, led_g = seg["led"]
        print(f"\n[{i}/{len(segments)}] {_c(_Y, f'{emotion:12s}')} {_c(_DIM, f'[{bar}]' )} {intensity:.2f}")
        print(f"  💬 {seg['text']}")
        print(f"  🎬 {_c(_DIM, ', '.join(seg['actions']) if seg['actions'] else '(none)')}")
        print(f"  🦾 PAN={pose[0]} TILT={pose[1]} ROLL={pose[2]}  LED R={led_r} G={led_g}")
    print(_c(_B, "─" * 65) + "\n")


def show_playing(index: int, total: int, segment: dict) -> None:
    emotion = segment["emotion"]
    text    = segment["text"]
    print(f"{_c(_G, f'▶ [{index+1}/{total}]')} {_c(_Y, emotion)} — {text}")


def show_error(msg: str) -> None:
    print(_c(_R, f"\n⚠  {msg}"))


def show_ready() -> None:
    print(_c(_DIM, "\n✅ Ready. (Ctrl+C to quit, type 'quit' to exit)"))
