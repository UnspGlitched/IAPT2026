/*
  UNO_USB_Serial_Motor_Test.ino

  Purpose:
  - Tests whether the UNO motor code responds to single serial characters.
  - Upload to the UNO.
  - Open Arduino Serial Monitor at 9600 baud.
  - Send: F, B, L, R, S.

  If this moves from Serial Monitor but not from Wi-Fi, the ESP32 is receiving
  HTTP but the ESP32->UNO serial path is not connected/selected correctly.
*/

static const int PIN_STBY = 3;
static const int PIN_PWM_RIGHT = 5;
static const int PIN_PWM_LEFT = 6;
static const int PIN_RIGHT_DIR = 7;
static const int PIN_LEFT_DIR = 8;

static const int RIGHT_FORWARD_SPEED = 80;
static const int LEFT_FORWARD_SPEED = 95;
static const int TURN_SPEED = 95;
static const unsigned long SERIAL_TIMEOUT_MS = 1500;

char currentCommand = 'S';
char lastAppliedCommand = '?';
unsigned long lastCommandTime = 0;

bool isValidCommand(char c) {
  c = toupper(c);
  return c == 'F' || c == 'B' || c == 'L' || c == 'R' || c == 'S';
}

void motorControl(bool rightForward, int rightSpeed, bool leftForward, int leftSpeed) {
  rightSpeed = constrain(rightSpeed, 0, 255);
  leftSpeed = constrain(leftSpeed, 0, 255);

  if (rightSpeed == 0 && leftSpeed == 0) {
    analogWrite(PIN_PWM_RIGHT, 0);
    analogWrite(PIN_PWM_LEFT, 0);
    digitalWrite(PIN_STBY, LOW);
    return;
  }

  digitalWrite(PIN_STBY, HIGH);
  digitalWrite(PIN_RIGHT_DIR, rightForward ? HIGH : LOW);
  digitalWrite(PIN_LEFT_DIR, leftForward ? HIGH : LOW);
  analogWrite(PIN_PWM_RIGHT, rightSpeed);
  analogWrite(PIN_PWM_LEFT, leftSpeed);
}

void stopMotors() { motorControl(false, 0, false, 0); }
void moveForward() { motorControl(true, RIGHT_FORWARD_SPEED, true, LEFT_FORWARD_SPEED); }
void moveBackward() { motorControl(false, RIGHT_FORWARD_SPEED, false, LEFT_FORWARD_SPEED); }
void turnLeft() { motorControl(true, TURN_SPEED, false, TURN_SPEED); }
void turnRight() { motorControl(false, TURN_SPEED, true, TURN_SPEED); }

void applyCommand(char command) {
  switch (command) {
    case 'F': moveForward(); break;
    case 'B': moveBackward(); break;
    case 'L': turnLeft(); break;
    case 'R': turnRight(); break;
    case 'S': default: stopMotors(); break;
  }
  lastAppliedCommand = command;
}

void setup() {
  pinMode(PIN_STBY, OUTPUT);
  pinMode(PIN_PWM_RIGHT, OUTPUT);
  pinMode(PIN_PWM_LEFT, OUTPUT);
  pinMode(PIN_RIGHT_DIR, OUTPUT);
  pinMode(PIN_LEFT_DIR, OUTPUT);
  pinMode(LED_BUILTIN, OUTPUT);

  Serial.begin(9600);
  lastCommandTime = millis();
  stopMotors();

  Serial.println("UNO USB Serial Motor Test ready.");
  Serial.println("Send F, B, L, R, or S at 9600 baud.");
}

void loop() {
  while (Serial.available() > 0) {
    char c = toupper(Serial.read());
    if (c == '\n' || c == '\r' || c == ' ') continue;

    if (isValidCommand(c)) {
      currentCommand = c;
      lastCommandTime = millis();
      digitalWrite(LED_BUILTIN, !digitalRead(LED_BUILTIN));
      Serial.print("Received: ");
      Serial.println(c);
    } else {
      currentCommand = 'S';
      lastCommandTime = millis();
      Serial.println("Invalid input, stopping.");
    }
  }

  if (millis() - lastCommandTime > SERIAL_TIMEOUT_MS) {
    currentCommand = 'S';
  }

  if (currentCommand != lastAppliedCommand) {
    applyCommand(currentCommand);
  }
}
