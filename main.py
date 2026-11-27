
"""
Bujji v3 — Main Orchestrator

Pipeline:
    Mic/Text -> STT -> Gemini -> Response Validation
    -> TTS -> Speech + synchronized movement

Hardware:
    ESP32 Wi-Fi HTTP
    PAN servo  -> GPIO 18
    TILT servo -> GPIO 19
    Single LED -> GPIO 21

Behavior:
    Thinking movements only during Gemini processing.
    Emotional movements only during speech.
    No movement while waiting for the next query.
"""

from __future__ import annotations

import argparse
import threading

from config import TTS_VOICE, ACTIVE_PERSONALITY

from voice_input import (
    record_audio,
    transcribe,
    list_audio_devices,
)

from llm_client import (
    call_llm,
    mock_llm,
    reset_conversation,
)

from reaction import validate_and_normalize

from speech_output import synthesize_segments_sync

from movement_scheduler import (
    execute_response,
    thinking_loop,
)

from esp32_link import ESP32Link

from terminal_display import (
    print_header,
    show_listening,
    show_thinking,
    show_synthesising,
    show_segments,
    show_playing,
    show_error,
    show_ready,
)


# ============================================================
# NO-OP ESP32
# ============================================================

class _NoopLink:

    def pose(self, *a, **k):
        pass

    def action(self, *a):
        pass

    def led(self, *a):
        pass

    def idle(self):
        pass

    def reset(self):
        pass

    def close(self):
        pass


# ============================================================
# THINKING THREAD MANAGEMENT
# ============================================================

def start_thinking_animation(link):

    stop_event = threading.Event()
    thread = None

    if not isinstance(link, _NoopLink):

        thread = threading.Thread(
            target=thinking_loop,
            args=(link, stop_event),
            daemon=True,
            name="BujjiThinking",
        )

        thread.start()

    return stop_event, thread


def stop_thinking_animation(link, stop_event, thread):

    # Request immediate stop
    stop_event.set()

    # Wait until thinking movement has completely stopped
    if thread is not None and thread.is_alive():
        thread.join()

    # Safety reset after thread has stopped
    if not isinstance(link, _NoopLink):
        link.reset()


# ============================================================
# SINGLE INTERACTION
# ============================================================

def run_once(
    args: argparse.Namespace,
    link,
    personality: str,
) -> bool:

    """
    Runs one complete interaction.

    Returns:
        True  -> Continue conversation
        False -> Exit requested
    """

    # --------------------------------------------------------
    # 1. INPUT
    # --------------------------------------------------------

    if args.text:

        user_text = args.text.strip()

        # Text is only used once
        args.text = None

    elif args.mic:

        show_listening()

        audio = record_audio(args.device)
        user_text = transcribe(audio)

    else:

        raw = input("\n💬 You (or Enter for mic): ").strip()

        if raw:
            user_text = raw

        else:
            show_listening()

            audio = record_audio(args.device)
            user_text = transcribe(audio)

    # --------------------------------------------------------
    # 2. INPUT VALIDATION
    # --------------------------------------------------------

    if not user_text:

        show_error("No speech detected — try again.")

        return True

    if user_text.lower().strip() in {
        "quit",
        "exit",
        "bye",
        "stop",
    }:

        print("👋 Bye!")

        return False

    print(f"\n🗣 YOU: {user_text}")

    # --------------------------------------------------------
    # 3. THINKING ANIMATION
    # --------------------------------------------------------

    stop_event, thinking_thread = start_thinking_animation(link)

    show_thinking()

    # --------------------------------------------------------
    # 4. GEMINI RESPONSE
    # --------------------------------------------------------

    payload = None
    llm_error = None

    try:

        if args.mock_llm:

            payload = mock_llm(user_text)

        else:

            payload = call_llm(
                user_text,
                personality,
            )

    except Exception as exc:

        llm_error = exc

    finally:

        # STOP thinking immediately after Gemini finishes
        stop_thinking_animation(
            link,
            stop_event,
            thinking_thread,
        )

    if llm_error is not None:

        show_error(f"LLM error: {llm_error}")

        return True

    # --------------------------------------------------------
    # 5. VALIDATE RESPONSE
    # --------------------------------------------------------

    try:

        segments = validate_and_normalize(payload, user_text=user_text)

    except ValueError as exc:

        show_error(f"Parse error: {exc}")

        link.reset()

        return True

    show_segments(segments)

    # --------------------------------------------------------
    # 6. TERMINAL PREVIEW MODE
    # --------------------------------------------------------

    if args.no_tts:

        link.reset()

        return True

    # --------------------------------------------------------
    # 7. GENERATE AUDIO
    # --------------------------------------------------------

    show_synthesising()

    try:

        audio_items = synthesize_segments_sync(
            segments,
            TTS_VOICE,
        )

    except Exception as exc:

        show_error(f"TTS error: {exc}")

        link.reset()

        return True

    # --------------------------------------------------------
    # 8. PLAY AUDIO + MOVEMENT
    # --------------------------------------------------------

    total_segments = len(audio_items)

    def on_segment_start(idx, segment):

        show_playing(
            idx,
            total_segments,
            segment,
        )

    try:

        if isinstance(link, _NoopLink):

            from speech_output import play_audio_file

            for idx, item in enumerate(audio_items):

                on_segment_start(
                    idx,
                    item["segment"],
                )

                play_audio_file(item["path"])

        else:

            execute_response(
                audio_items,
                link,
                on_segment_start=on_segment_start,
            )

    except Exception as exc:

        show_error(f"Playback error: {exc}")

        link.reset()

        return True

    # --------------------------------------------------------
    # 9. READY FOR NEXT INTERACTION
    # --------------------------------------------------------

    # Robot is now stationary and neutral
    link.reset()

    show_ready()

    return True


# ============================================================
# MAIN
# ============================================================

def main():

    parser = argparse.ArgumentParser(
        description="Bujji v3 — AI Robotic Head",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # INPUT

    parser.add_argument(
        "--text",
        help="Single text input",
    )

    parser.add_argument(
        "--mic",
        action="store_true",
        help="Force microphone input",
    )

    parser.add_argument(
        "--loop",
        action="store_true",
        help="Continuous conversation",
    )

    # AI

    parser.add_argument(
        "--mock-llm",
        action="store_true",
        help="Offline mock LLM",
    )

    parser.add_argument(
        "--personality",
        default=ACTIVE_PERSONALITY,
        choices=[
            "FRIEND",
            "WIFEY",
            "AYOTHER",
            "ASSISTANT",
        ],
        help="Bujji personality",
    )

    parser.add_argument(
        "--reset-mem",
        action="store_true",
        help="Reset conversation history",
    )

    # AUDIO

    parser.add_argument(
        "--no-tts",
        action="store_true",
        help="Disable speech playback",
    )

    parser.add_argument(
        "--device",
        type=int,
        default=None,
        help="Microphone device index",
    )

    parser.add_argument(
        "--list-devices",
        action="store_true",
        help="List microphone devices",
    )

    # HARDWARE

    parser.add_argument(
        "--no-esp32",
        action="store_true",
        help="Disable ESP32 hardware control",
    )

    args = parser.parse_args()

    # --------------------------------------------------------
    # LIST AUDIO DEVICES
    # --------------------------------------------------------

    if args.list_devices:

        list_audio_devices()

        return

    # --------------------------------------------------------
    # START
    # --------------------------------------------------------

    print_header(args.personality)

    if args.reset_mem:
        reset_conversation()

    # --------------------------------------------------------
    # ESP32 WI-FI INITIALISATION
    # --------------------------------------------------------

    if args.no_esp32:

        link = _NoopLink()

        print("[ESP32] Hardware disabled.")

    else:

        link = ESP32Link()

    # --------------------------------------------------------
    # DETERMINE MODE
    # --------------------------------------------------------

    loop_mode = (
        args.loop
        or (
            args.text is None
            and not args.mic
        )
    )

    # --------------------------------------------------------
    # RUN
    # --------------------------------------------------------

    try:

        if loop_mode:

            args.mic = True

            while True:

                keep_running = run_once(
                    args,
                    link,
                    args.personality,
                )

                if not keep_running:
                    break

        else:

            run_once(
                args,
                link,
                args.personality,
            )

    except KeyboardInterrupt:

        print("\n\n🛑 Bujji stopped.")

    finally:

        # Safety reset on exit
        try:
            link.reset()
        except Exception:
            pass

        try:
            link.close()
        except Exception:
            pass

        print("Session ended.")


# ============================================================
# EXECUTION
# ============================================================

if __name__ == "__main__":
    main()
