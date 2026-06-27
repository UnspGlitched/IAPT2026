/*
  UNO_Gesture_Motor_Controller.ino
  ELEGOO Smart Robot Car Kit V4.0 motor receiver

  What this does:
  - Runs on the Arduino UNO / car controller board
  - Receives simple serial commands from the ESP32/camera module:
      F = forward
      B = backward
      L = left pivot
      R = right pivot
      S = stop
  - Controls the ELEGOO V4.0 motor pins directly
  - Stops automatically if commands stop arriving
  - Stops if the front ultrasonic sensor sees a close obstacle while moving forward

  Upload this to the Arduino UNO, not to the ESP32/camera module.
*/

// =====================================================
// ELEGOO Smart Robot Car Kit V4.0 pin map
// =====================================================
static const int PIN_STBY = 3;
static const int PIN_PWM_RIGHT = 5;
static const int PIN_PWM_LEFT = 6;
static const int PIN_RIGHT_DIR = 7;
static const int PIN_LEFT_DIR = 8;

static const int PIN_TRIG = 13;
static const int PIN_ECHO = 12;

// =====================================================
// Speed tuning
// =====================================================S
static const int RIGHT_FORWARD_SPEED = 55;
static const int LEFT_FORWARD_SPEED = 75;

static const int RIGHT_BACKWARD_SPEED = 65;
static const int LEFT_BACKWARD_SPEED = 75;

static const int TURN_SPEED = 90;

// =====================================================
// Safety tuning
// =====================================================
static const unsigned long SERIAL_TIMEOUT_MS = 900;
static const unsigned long ULTRASONIC_CHECK_INTERVAL_MS = 60;
static const int FRONT_STOP_DISTANCE_CM = 10;

char currentCommand = 'S';
char lastAppliedCommand = '?';
unsigned long lastCommandTime = 0;
unsigned long lastUltrasonicCheck = 0;

bool obstacleStopActive = false;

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

  // In the official ELEGOO firmware, direction=true is used for forward.
  digitalWrite(PIN_RIGHT_DIR, rightForward ? HIGH : LOW);
  digitalWrite(PIN_LEFT_DIR, leftForward ? HIGH : LOW);

  analogWrite(PIN_PWM_RIGHT, rightSpeed);
  analogWrite(PIN_PWM_LEFT, leftSpeed);
}

void stopMotors() {
  motorControl(false, 0, false, 0);
}

void moveForward() {
  motorControl(true, RIGHT_FORWARD_SPEED, true, LEFT_FORWARD_SPEED);
}

void moveBackward() {
  motorControl(false, RIGHT_BACKWARD_SPEED, false, LEFT_BACKWARD_SPEED);
}

void turnLeft() {
  motorControl(true, TURN_SPEED, false, TURN_SPEED);
}

void turnRight() {
  motorControl(false, TURN_SPEED, true, TURN_SPEED);
}

long readFrontDistanceCm() {
  digitalWrite(PIN_TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(PIN_TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(PIN_TRIG, LOW);

  unsigned long duration = pulseIn(PIN_ECHO, HIGH, 15000UL);
  if (duration == 0) {
    return 999;  // timeout: treat as far away
  }

  long distance = duration / 58;
  if (distance < 2) {
    return 999;  // filter invalid tiny readings
  }
  return distance;
}

void applyCommand(char command) {
  command = toupper(command);
  if (!isValidCommand(command)) {
    command = 'S';
  }

  switch (command) {
    case 'F':
      moveForward();
      break;
    case 'B':
      moveBackward();
      break;
    case 'L':
      turnLeft();
      break;
    case 'R':
      turnRight();
      break;
    case 'S':
    default:
      stopMotors();
      break;
  }

  lastAppliedCommand = command;
}

void readSerialCommands() {
  while (Serial.available() > 0) {
    char c = Serial.read();
    c = toupper(c);

    if (c == '\n' || c == '\r' || c == ' ') {
      continue;
    }

    if (isValidCommand(c)) {
      currentCommand = c;
      lastCommandTime = millis();
      obstacleStopActive = false;
    } else {
      // Unknown input means fail safe.
      currentCommand = 'S';
      lastCommandTime = millis();
      obstacleStopActive = false;
    }
  }
}

void enforceSerialTimeout() {
  if (millis() - lastCommandTime > SERIAL_TIMEOUT_MS) {
    currentCommand = 'S';
  }
}

void enforceFrontSafety() {
  if (currentCommand != 'F') {
    return;
  }

  if (millis() - lastUltrasonicCheck < ULTRASONIC_CHECK_INTERVAL_MS) {
    return;
  }
  lastUltrasonicCheck = millis();

  long cm = readFrontDistanceCm();
  if (cm <= FRONT_STOP_DISTANCE_CM) {
    currentCommand = 'S';
    obstacleStopActive = true;
  }
}

void setup() {
  pinMode(PIN_STBY, OUTPUT);
  pinMode(PIN_PWM_RIGHT, OUTPUT);
  pinMode(PIN_PWM_LEFT, OUTPUT);
  pinMode(PIN_RIGHT_DIR, OUTPUT);
  pinMode(PIN_LEFT_DIR, OUTPUT);

  pinMode(PIN_TRIG, OUTPUT);
  pinMode(PIN_ECHO, INPUT);

  Serial.begin(9600);
  lastCommandTime = millis();

  stopMotors();
}

void loop() {
  readSerialCommands();
  enforceSerialTimeout();
  enforceFrontSafety();

  if (currentCommand != lastAppliedCommand) {
    applyCommand(currentCommand);
  }
}
