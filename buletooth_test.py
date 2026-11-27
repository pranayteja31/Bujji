
import urllib.request
import urllib.parse

# Replace with your ESP32 IP address
BUJJI_IP = "192.168.1.4"

BASE_URL = f"http://{BUJJI_IP}"


def send_command(command):
    try:
        params = urllib.parse.urlencode({"command": command})
        url = f"{BASE_URL}/cmd?{params}"

        with urllib.request.urlopen(url, timeout=3) as response:
            print("BUJJI:", response.read().decode())

    except Exception as e:
        print("Connection error:", e)


def move_servo(axis, angle):
    try:
        params = urllib.parse.urlencode({
            "axis": axis,
            "angle": angle
        })

        url = f"{BASE_URL}/move?{params}"

        with urllib.request.urlopen(url, timeout=3) as response:
            print(response.read().decode())

    except Exception as e:
        print("Connection error:", e)


pan = 90
tilt = 90

STEP = 10

print("\n========== BUJJI WIFI CONTROLLER ==========")
print("""
Commands:

CENTER
NOD
SHAKE

HAPPY
ANGRY
NORMAL
EYESOFF

PAN 45
PAN 135

TILT 60
TILT 120

W = Tilt Up
S = Tilt Down
A = Pan Left
D = Pan Right
C = Center

EXIT
""")

while True:

    command = input("\nEnter command: ").strip().upper()

    if command == "EXIT":
        break

    elif command == "CENTER":
        pan = 90
        tilt = 90
        send_command("CENTER")

    elif command == "NOD":
        send_command("NOD")

    elif command == "SHAKE":
        send_command("SHAKE")

    elif command in ["HAPPY", "ANGRY", "NORMAL", "EYESOFF"]:
        send_command(command)

    elif command == "C":
        pan = 90
        tilt = 90
        send_command("CENTER")

    elif command == "W":
        tilt = max(30, tilt - STEP)
        move_servo("TILT", tilt)

    elif command == "S":
        tilt = min(150, tilt + STEP)
        move_servo("TILT", tilt)

    elif command == "A":
        pan = max(20, pan - STEP)
        move_servo("PAN", pan)

    elif command == "D":
        pan = min(160, pan + STEP)
        move_servo("PAN", pan)

    elif command.startswith("PAN "):
        try:
            pan = int(command.split()[1])
            pan = max(20, min(160, pan))
            move_servo("PAN", pan)
        except ValueError:
            print("Invalid PAN angle")

    elif command.startswith("TILT "):
        try:
            tilt = int(command.split()[1])
            tilt = max(30, min(150, tilt))
            move_servo("TILT", tilt)
        except ValueError:
            print("Invalid TILT angle")

    else:
        print("Invalid command")
