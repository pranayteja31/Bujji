# 🤖 Bujji v3 — AI-Powered Emotionally Expressive Robotic Head

Bujji is a conversational robot head powered by **Gemini AI**. It listens to your speech (Hinglish / Telugu / English), generates emotionally-tagged responses, moves its servo head in sync with speech, and lights up its eye LEDs to match its mood.

---

## Architecture

```
Mic / BT Headset
      │
      ▼
[voice_input.py]  — Faster Whisper STT (CPU/INT8, multilingual auto-detect)
      │
      ▼  user text
[llm_client.py]  — Gemini 2.0 Flash (chat session, personality, structured JSON)
      │
      ├──► [movement_scheduler.py] thinking_loop ──► ESP32 (THINKING pose while waiting)
      │
      ▼  segments [{text, emotion, actions, intensity}]
[reaction.py]  — Validate & normalise LLM output
      │
      ├──► [terminal_display.py]  — Print emotion timeline
      │
      ▼
[speech_output.py]  — edge-tts → MP3 per segment (measures duration)
      │
      ▼  audio items [{path, duration, segment}]
[movement_scheduler.execute_response]
      ├──► [esp32_link.py] POSE + LED (before segment starts)
      ├──► [esp32_link.py] ACTION x N (timed during playback with threading.Timer)
      └──► play_audio_file (blocks for segment duration)
```

---

## Hardware

| Component | Role |
|---|---|
| Laptop (i5, 16 GB, NVIDIA, Windows) | AI brain — STT, LLM, TTS, orchestration |
| ESP32 | Motor controller — receives serial commands |
| Servo × 3 | Pan (left/right) · Tilt (up/down) · Roll (side tilt) |
| Red LED × 2 | Eye red channel |
| Green LED × 2 | Eye green channel |
| Microphone | Built-in laptop mic or BT headset (Windows default input) |
| Speaker | Laptop speaker or BT headset output |

### Bluetooth Mic Setup
1. Pair your BT headset in Windows Bluetooth settings.
2. Set it as the **Default Recording Device** in Sound settings, **or**
3. Find its device index with `python main.py --list-devices` and pass `--device N`.

---

## Setup (Windows PowerShell)

### 1. Create virtual environment
```powershell
cd bujji_voice_emotion_v2
py -3 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 2. Install dependencies
```powershell
pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Set your Gemini API key
Get a free key at https://aistudio.google.com
```powershell
$env:GEMINI_API_KEY = "YOUR_KEY_HERE"
```

### 4. (Optional) Set ESP32 port
```powershell
$env:ESP32_PORT = "COM5"   # find your port in Device Manager
```

### 5. (Optional) Change personality
```powershell
$env:BUJJI_PERSONALITY = "WIFEY"   # FRIEND | WIFEY | AYOTHER | ASSISTANT
```

---

## Running Bujji

### Pan / tilt web remote

Start the remote in a separate terminal while the ESP32 is powered on:

```powershell
python remote_controller.py
```

Open <http://127.0.0.1:8765> to control pan (20–160°) and tilt (30–150°). The sliders send positions as you move them. Center moves both servos to 90°; Reset also turns off the LED and resets the controller.

To control Bujji from a phone or another device on the same trusted Wi-Fi network, bind to the LAN interfaces:

```powershell
python remote_controller.py --host 0.0.0.0
```

Then open `http://<computer-LAN-IP>:8765` on that device. The remote has no login, so use this only on a trusted network. The default localhost binding is only accessible from the computer running it.

### Test 1 — Fully offline (no API, no audio, no ESP32)
```powershell
python main.py --text "I finally finished my project!" --mock-llm --no-tts --no-esp32
```
Prints the emotion timeline. Run this first to verify everything imports correctly.

### Test 2 — Real LLM, typed text, no audio/ESP32
```powershell
python main.py --text "I am so excited, yaar! Finally it is working!" --no-tts --no-esp32
```
Calls Gemini, displays emotion/action plan. No audio or hardware needed.

### Test 3 — Mic input, mock LLM, no audio/ESP32
```powershell
python main.py --mic --mock-llm --no-tts --no-esp32
```
Tests microphone + Faster Whisper STT. Press Enter to start/stop recording.

### Test 4 — Full pipeline, typed text, no ESP32
```powershell
python main.py --text "Tell me something exciting!" --no-esp32
```
Calls Gemini + edge-tts. Plays audio through your speaker. No hardware needed.

### Test 5 — Full pipeline with continuous mic loop, no ESP32
```powershell
python main.py --loop --no-esp32
```
Continuous conversation. Press Enter to start each utterance, Enter again to stop.

### Test 6 — Full pipeline WITH ESP32
```powershell
$env:ESP32_PORT = "COM5"
python main.py --loop
```
Full system: mic → Gemini → TTS + servo movements + LEDs.

### Test 7 — Wifey personality
```powershell
python main.py --loop --no-esp32 --personality WIFEY
```

### Test 8 — Bluetooth mic
```powershell
python main.py --list-devices          # find your BT mic index
python main.py --loop --device 3       # replace 3 with your index
```

---

## Command Reference

```
python main.py [options]

  --text TEXT        Single text input (skips mic)
  --mic              Force microphone input
  --loop             Continuous conversation loop
  --mock-llm         Use offline mock LLM (no API key needed)
  --no-tts           Skip audio synthesis and playback
  --no-esp32         Skip all ESP32 serial commands
  --personality X    FRIEND | WIFEY | AYOTHER | ASSISTANT
  --port COM5        Override ESP32 serial port
  --device N         Audio input device index (from --list-devices)
  --list-devices     Show all audio input devices and exit
  --reset-mem        Clear conversation memory before starting
```

---

## ESP32 Serial Protocol

The laptop sends newline-terminated ASCII commands:

| Command | Example | Meaning |
|---|---|---|
| `POSE:<pan>,<tilt>,<roll>,<speed>` | `POSE:90,82,90,1.2` | Move to absolute pose |
| `ACTION:<name>` | `ACTION:QUICK_NOD` | Execute named action macro |
| `LED:<red>,<green>` | `LED:0,255` | Set eye LED colour |
| `IDLE` | `IDLE` | Enter gentle idle sway |
| `RESET` | `RESET` | Return to centre |

Servo angles: 90 = centre. Calibrate safe min/max per axis before connecting motors.

### Allowed Action Names
`QUICK_NOD` `SLOW_NOD` `LOOK_LEFT` `LOOK_RIGHT` `LOOK_UP` `LOOK_DOWN`
`TILT_LEFT` `TILT_RIGHT` `RETURN_CENTER` `SMALL_IDLE` `SHAKE_HEAD` `SCAN` `BOW` `ALERT`

---

## Emotion Presets

| Emotion | Pan | Tilt | Roll | LED (R,G) | Speed |
|---|---|---|---|---|---|
| NEUTRAL | 90 | 90 | 90 | 0, 50 | 1.0× |
| HAPPY | 90 | 82 | 90 | 0, 200 | 1.2× |
| EXCITED | 90 | 72 | 90 | 0, 255 | 1.8× |
| SAD | 90 | 108 | 90 | 150, 0 | 0.6× |
| THINKING | 105 | 80 | 90 | 0, 120 | 0.8× |
| CURIOUS | 110 | 78 | 100 | 0, 180 | 1.0× |
| SURPRISED | 90 | 65 | 90 | 200, 200 | 2.0× |
| SERIOUS | 90 | 98 | 90 | 100, 0 | 0.9× |
| WARM | 98 | 85 | 95 | 0, 160 | 0.8× |
| CONFUSED | 105 | 90 | 108 | 100, 100 | 0.9× |
| DETERMINED | 90 | 95 | 90 | 200, 50 | 1.3× |

---

## Adding a New Personality

Edit `config.py`:
```python
PERSONALITIES["ROAST"] = {
    "name": "Roaster",
    "system_prompt": "You are Bujji, a friendly but savage roaster robot. ...",
}
```
Then run with `--personality ROAST`.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| `GEMINI_API_KEY not set` | `$env:GEMINI_API_KEY = "your-key"` |
| Gemini 503 error | Auto-retried 3× with back-off; check your quota |
| No audio input detected | Run `--list-devices`, use correct `--device N` |
| `cublas64_12.dll` missing | Already using CPU/INT8 — no CUDA needed |
| ESP32 not connecting | Check port in Device Manager; run `--no-esp32` to skip |
| `mutagen` import error | `pip install mutagen` |
| `pyserial` import error | `pip install pyserial` |
| TTS no sound | Check Windows default audio output device |

---

## File Map

| File | Purpose |
|---|---|
| `main.py` | Orchestrator, CLI, interaction loop |
| `config.py` | All constants, emotion presets, personalities |
| `emotion_engine.py` | Lookup tables, action/emotion validation |
| `voice_input.py` | Mic/BT capture + Faster Whisper STT |
| `llm_client.py` | Gemini API, chat session, retry logic |
| `reaction.py` | LLM output validation & normalisation |
| `speech_output.py` | edge-tts synthesis + pygame playback |
| `movement_scheduler.py` | Synchronised ESP32 dispatch |
| `esp32_link.py` | Serial link with auto-reconnect + stub fallback |
| `terminal_display.py` | ANSI terminal emotion display |
| `requirements.txt` | Python dependencies |
