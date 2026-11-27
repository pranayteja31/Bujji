#include <WiFi.h>
#include <WebServer.h>
#include <ESP32Servo.h>

// ==========================================
// WIFI
// ==========================================

const char* ssid = "Your_Wifi";
const char* password = "Your_wifi_password";

WebServer server(80);

// ==========================================
// HARDWARE
// ==========================================

Servo panServo;
Servo tiltServo;

const int PAN_PIN = 18;
const int TILT_PIN = 19;
const int LED_PIN = 21;

int panAngle = 90;
int tiltAngle = 90;


// ==========================================
// HEAD MOVEMENTS
// ==========================================

void centerHead() {
  panAngle = 90;
  tiltAngle = 90;

  panServo.write(panAngle);
  tiltServo.write(tiltAngle);
}

void nod() {
  tiltServo.write(65);
  delay(400);

  tiltServo.write(115);
  delay(400);

  tiltServo.write(90);
  tiltAngle = 90;
}

void shake() {
  panServo.write(60);
  delay(400);

  panServo.write(120);
  delay(400);

  panServo.write(90);
  panAngle = 90;
}


// ==========================================
// SINGLE LED
// ==========================================

void ledOn() {
  digitalWrite(LED_PIN, HIGH);
}

void ledOff() {
  digitalWrite(LED_PIN, LOW);
}

void happy() {
  ledOn();
}

void angry() {
  ledOn();
}

void normalEyes() {
  ledOff();
}

void eyesOff() {
  ledOff();
}


// ==========================================
// COMMAND HANDLER
// ==========================================

void handleCommand() {

  if (!server.hasArg("command")) {
    server.send(400, "text/plain", "Missing command");
    return;
  }

  String command = server.arg("command");
  command.toUpperCase();

  if (command == "CENTER") {
    centerHead();
  }

  else if (command == "NOD") {
    nod();
  }

  else if (command == "SHAKE") {
    shake();
  }

  else if (command == "TILTLEFT") {
    tiltAngle = 60;
    tiltServo.write(tiltAngle);
  }

  else if (command == "TILTRIGHT") {
    tiltAngle = 120;
    tiltServo.write(tiltAngle);
  }

  // Single LED commands
  else if (command == "LEDON") {
    ledOn();
  }

  else if (command == "LEDOFF") {
    ledOff();
  }

  // Compatibility with Python emotion commands
  else if (command == "HAPPY") {
    happy();
  }

  else if (command == "ANGRY") {
    angry();
  }

  else if (command == "NORMAL") {
    normalEyes();
  }

  else if (command == "EYESOFF") {
    eyesOff();
  }

  else {
    server.send(400, "text/plain", "Unknown command");
    return;
  }

  server.send(
    200,
    "text/plain",
    "Executed: " + command
  );
}


// ==========================================
// SERVO MOVE HANDLER
// ==========================================

void handleMove() {

  if (!server.hasArg("axis") || !server.hasArg("angle")) {
    server.send(400, "text/plain", "Missing axis or angle");
    return;
  }

  String axis = server.arg("axis");
  axis.toUpperCase();

  int angle = server.arg("angle").toInt();

  if (axis == "PAN") {

    angle = constrain(angle, 20, 160);

    panAngle = angle;
    panServo.write(angle);
  }

  else if (axis == "TILT") {

    angle = constrain(angle, 30, 150);

    tiltAngle = angle;
    tiltServo.write(angle);
  }

  else {

    server.send(400, "text/plain", "Invalid axis");
    return;
  }

  server.send(
    200,
    "text/plain",
    axis + " moved to " + String(angle)
  );
}


// ==========================================
// SETUP
// ==========================================

void setup() {

  Serial.begin(115200);

  // LED
  pinMode(LED_PIN, OUTPUT);
  ledOff();

  // Servos
  panServo.setPeriodHertz(50);
  tiltServo.setPeriodHertz(50);

  panServo.attach(PAN_PIN, 500, 2400);
  tiltServo.attach(TILT_PIN, 500, 2400);

  centerHead();

  // WiFi
  WiFi.begin(ssid, password);

  Serial.print("Connecting to WiFi");

  while (WiFi.status() != WL_CONNECTED) {

    delay(500);
    Serial.print(".");
  }

  Serial.println();
  Serial.println("WiFi connected!");

  Serial.print("IP Address: ");
  Serial.println(WiFi.localIP());

  // Routes
  server.on("/", []() {
    server.send(
      200,
      "text/plain",
      "BUJJI ONLINE - 2 SERVOS + SINGLE LED"
    );
  });

  server.on("/cmd", handleCommand);
  server.on("/move", handleMove);

  server.begin();

  Serial.println("Web server started");
}


// ==========================================
// MAIN LOOP
// ==========================================

void loop() {
  server.handleClient();
}