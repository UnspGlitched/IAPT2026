/*
  ESP32_Gesture_WiFi_Bridge.ino
  ELEGOO Smart Robot Car Kit V4.0 gesture-control Wi-Fi bridge

  What this does:
  - Creates a Wi-Fi access point called ElegooGestureBot
  - Receives laptop commands over HTTP, for example:
      http://192.168.4.1/cmd?move=F
  - Sends a single-character command to the Arduino UNO over Serial2:
      F = forward
      B = backward
      L = left
      R = right
      S = stop

  Upload this to the ESP32/camera module, not to the Arduino UNO.
*/

#include <WiFi.h>
#include <WebServer.h>

// =====================================================
// Wi-Fi mode
// =====================================================S
#define USE_ACCESS_POINT true

const char* AP_SSID = "ElegooGestureBot";
const char* AP_PASSWORD = "gesture123";   // Must be at least 8 characters

// Optional station mode, only used if USE_ACCESS_POINT is false.
const char* HOME_WIFI_SSID = "YOUR_HOME_WIFI_NAME";
const char* HOME_WIFI_PASSWORD = "YOUR_HOME_WIFI_PASSWORD";

// =====================================================
// ESP32 <-> Arduino UNO serial link
// =====================================================
// These pins are commonly used for the ELEGOO V4 ESP32-WROVER bridge.
// If your camera module revision is different and the UNO receives nothing,
// check the ELEGOO camera module FAQ / wiring for its UART pins.
static const int ESP32_RX_FROM_UNO = 33;
static const int ESP32_TX_TO_UNO = 4;
static const uint32_t UNO_BAUD = 9600;

HardwareSerial UnoSerial(2);
WebServer server(80);

// =====================================================
// Command safety
// =====================================================
const unsigned long COMMAND_TIMEOUT_MS = 800;
const unsigned long STOP_RESEND_INTERVAL_MS = 250;

char lastCommand = 'S';
unsigned long lastCommandTime = 0;
unsigned long lastStopResend = 0;

bool isValidCommand(char c) {
  c = toupper(c);
  return c == 'F' || c == 'B' || c == 'L' || c == 'R' || c == 'S';
}

void sendToUno(char command) {
  command = toupper(command);
  if (!isValidCommand(command)) {
    command = 'S';
  }

  UnoSerial.write(command);
  UnoSerial.write('\n');

  Serial.print("Sent to UNO: ");
  Serial.println(command);
}

void addCorsHeaders() {
  server.sendHeader("Access-Control-Allow-Origin", "*");
  server.sendHeader("Access-Control-Allow-Methods", "GET, OPTIONS");
  server.sendHeader("Access-Control-Allow-Headers", "Content-Type");
}

void handleRoot() {
  addCorsHeaders();
  String html = "";
  html += "<html><body>";
  html += "<h2>ELEGOO Gesture Wi-Fi Bridge</h2>";
  html += "<p>Use /cmd?move=F, /cmd?move=L, /cmd?move=R, /cmd?move=B, or /cmd?move=S</p>";
  html += "<p>Status: <a href='/status'>/status</a></p>";
  html += "</body></html>";
  server.send(200, "text/html", html);
}

void handleCmd() {
  addCorsHeaders();

  String moveValue;
  if (server.hasArg("move")) {
    moveValue = server.arg("move");
  } else if (server.hasArg("cmd")) {
    moveValue = server.arg("cmd");
  } else {
    server.send(400, "application/json", "{\"ok\":false,\"error\":\"Missing move parameter\"}");
    return;
  }

  if (moveValue.length() == 0) {
    server.send(400, "application/json", "{\"ok\":false,\"error\":\"Empty command\"}");
    return;
  }

  char command = toupper(moveValue.charAt(0));
  if (!isValidCommand(command)) {
    sendToUno('S');
    lastCommand = 'S';
    lastCommandTime = millis();
    server.send(400, "application/json", "{\"ok\":false,\"error\":\"Invalid command; stopped robot\"}");
    return;
  }

  lastCommand = command;
  lastCommandTime = millis();
  sendToUno(command);

  String response = "{\"ok\":true,\"move\":\"";
  response += command;
  response += "\"}";
  server.send(200, "application/json", response);
}

void handleStatus() {
  addCorsHeaders();
  String response = "{";
  response += "\"ok\":true,";
  response += "\"lastCommand\":\"";
  response += lastCommand;
  response += "\",";
  response += "\"millisecondsSinceCommand\":";
  response += String(millis() - lastCommandTime);
  response += ",";
  response += "\"ip\":\"";
  response += WiFi.localIP().toString();
  response += "\"";
  response += "}";
  server.send(200, "application/json", response);
}

void handleOptions() {
  addCorsHeaders();
  server.send(204);
}

void setupWifi() {
#if USE_ACCESS_POINT
  WiFi.mode(WIFI_AP);
  bool ok = WiFi.softAP(AP_SSID, AP_PASSWORD);
  delay(300);

  Serial.println();
  Serial.println("Wi-Fi AP mode");
  Serial.print("AP started: ");
  Serial.println(ok ? "yes" : "no");
  Serial.print("SSID: ");
  Serial.println(AP_SSID);
  Serial.print("Password: ");
  Serial.println(AP_PASSWORD);
  Serial.print("Robot IP: ");
  Serial.println(WiFi.softAPIP());
#else
  WiFi.mode(WIFI_STA);
  WiFi.begin(HOME_WIFI_SSID, HOME_WIFI_PASSWORD);
  Serial.print("Connecting to Wi-Fi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println();
  Serial.print("Robot IP: ");
  Serial.println(WiFi.localIP());
#endif
}

void setupServer() {
  server.on("/", HTTP_GET, handleRoot);
  server.on("/cmd", HTTP_GET, handleCmd);
  server.on("/cmd", HTTP_OPTIONS, handleOptions);
  server.on("/status", HTTP_GET, handleStatus);
  server.onNotFound([]() {
    addCorsHeaders();
    server.send(404, "application/json", "{\"ok\":false,\"error\":\"Not found\"}");
  });
  server.begin();
  Serial.println("HTTP server started");
}

void setup() {
  Serial.begin(115200);
  delay(500);

  UnoSerial.begin(UNO_BAUD, SERIAL_8N1, ESP32_RX_FROM_UNO, ESP32_TX_TO_UNO);
  delay(100);

  setupWifi();
  setupServer();

  lastCommand = 'S';
  lastCommandTime = millis();
  sendToUno('S');
}

void loop() {
  server.handleClient();

  // Hardware-level safety: if laptop stops sending commands,
  // stop the robot even if the previous command was forward/left/right.
  if (millis() - lastCommandTime > COMMAND_TIMEOUT_MS) {
    if (lastCommand != 'S' || millis() - lastStopResend > STOP_RESEND_INTERVAL_MS) {
      lastCommand = 'S';
      sendToUno('S');
      lastStopResend = millis();
    }
  }
}
