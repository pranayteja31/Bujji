
"""
Bujji v3 — ESP32 Wi-Fi Link
HTTP communication over home Wi-Fi.

Hardware:
    PAN   -> GPIO18
    TILT  -> GPIO19
    LED   -> GPIO21 (single LED)
"""

from __future__ import annotations

import threading
import urllib.request
import urllib.parse

from config import ESP32_IP, ESP32_TIMEOUT


class ESP32Link:

    def __init__(self, port=None, baud=None):
        self.base_url = f"http://{ESP32_IP}"
        self.timeout = ESP32_TIMEOUT

        self.pan = 90
        self.tilt = 90

        self._lock = threading.Lock()

        print(f"[ESP32] Wi-Fi link: {self.base_url}")

        try:
            with urllib.request.urlopen(
                self.base_url, timeout=self.timeout
            ) as response:
                print("[ESP32]", response.read().decode())

        except Exception as exc:
            print(f"[ESP32] Initial connection failed: {exc}")

    # --------------------------------------------------
    # HTTP communication
    # --------------------------------------------------

    def _request(self, endpoint, params=None):

        if params:
            query = urllib.parse.urlencode(params)
            url = f"{self.base_url}{endpoint}?{query}"
        else:
            url = f"{self.base_url}{endpoint}"

        try:
            with self._lock:
                with urllib.request.urlopen(
                    url, timeout=self.timeout
                ) as response:
                    result = response.read().decode()

            print(f"[ESP32] {result}")
            return True

        except Exception as exc:
            print(f"[ESP32] Request failed: {exc}")
            return False

    def _command(self, command):
        return self._request(
            "/cmd",
            {"command": command}
        )

    def _move(self, axis, angle):

        angle = int(angle)

        if axis == "PAN":
            angle = max(20, min(160, angle))
            self.pan = angle

        elif axis == "TILT":
            angle = max(30, min(150, angle))
            self.tilt = angle

        else:
            print(f"[ESP32] Invalid axis: {axis}")
            return False

        return self._request(
            "/move",
            {
                "axis": axis,
                "angle": angle
            }
        )

    # --------------------------------------------------
    # Pose control
    # --------------------------------------------------

    def pose(self, pan, tilt, roll=90, speed=1.0):

        # Roll and speed are currently unsupported.
        self._move("PAN", pan)
        self._move("TILT", tilt)

    # --------------------------------------------------
    # Action translation
    # --------------------------------------------------

    def action(self, name):

        name = str(name).upper().strip()

        action_map = {
            "QUICK_NOD": "NOD",
            "SLOW_NOD": "NOD",
            "NOD": "NOD",

            "SHAKE_HEAD": "SHAKE",
            "HEAD_SHAKE": "SHAKE",
            "SHAKE": "SHAKE",

            "RETURN_CENTER": "CENTER",
            "CENTER": "CENTER",

            "HAPPY": "HAPPY",
            "ANGRY": "ANGRY",
            "NORMAL": "NORMAL",
            "EYESOFF": "EYESOFF",

            "ALERT": "CENTER",
        }

        if name in action_map:
            self._command(action_map[name])
            return

        movement_map = {
            "LOOK_LEFT": ("PAN", 45),
            "LOOK_RIGHT": ("PAN", 135),

            "LOOK_UP": ("TILT", 60),
            "LOOK_DOWN": ("TILT", 120),

            "TILT_LEFT": ("PAN", 60),
            "TILT_RIGHT": ("PAN", 120),
        }

        if name in movement_map:
            axis, angle = movement_map[name]
            self._move(axis, angle)
            return

        if name == "SMALL_IDLE":
            self._move(
                "PAN",
                95 if self.pan < 95 else 85
            )
            return

        if name == "SCAN":
            self._move("PAN", 45)
            self._move("PAN", 135)
            self._move("PAN", 90)
            return

        if name == "BOW":
            self._move("TILT", 115)
            return

        if name == "SWEEP_RIGHT_TILT":
            # Begin just left of center, then sweep to the right limit
            # with a subtle tilt to the right.
            self.pose(80, 90)
            self.pose(160, 100)
            return

        print(f"[ESP32] Unsupported action: {name}")

    # --------------------------------------------------
    # Single LED control
    # --------------------------------------------------

    def led(self, red, green):

        red = int(red)
        green = int(green)

        # Single LED: color information cannot be represented.
        # Any non-zero emotional intensity turns the LED ON.
        if red > 0 or green > 0:
            self._command("LEDON")
        else:
            self._command("LEDOFF")

    # --------------------------------------------------
    # Other controls
    # --------------------------------------------------

    def idle(self):
        # No idle movement. Bujji remains stationary.
        pass

    def reset(self):

        self.pan = 90
        self.tilt = 90

        self._command("CENTER")
        self._command("NORMAL")
        self._command("LEDOFF")

    def close(self):
        print("[ESP32] Wi-Fi link closed.")
