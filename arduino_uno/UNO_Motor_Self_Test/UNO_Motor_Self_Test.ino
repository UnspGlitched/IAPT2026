/*
  UNO_Motor_Self_Test.ino

  Purpose:
  - Tests whether the UNO can drive the motors WITHOUT Wi-Fi and WITHOUT ESP32.
  - Upload to the UNO only.
  - Put the robot on a stand / lift the wheels before powering it.

  Expected sequence:
    stop -> forward -> stop -> backward -> stop -> left -> stop -> right -> stop
*/

static const int PIN_STBY = 3;
static const int PIN_PWM_RIGHT = 5;
static const int PIN_PWM_LEFT = 6;
static const int PIN_RIGHT_DIR = 7;
static const int PIN_LEFT_DIR = 8;

static const int RIGHT_FORWARD_SPEED = 80;
static const int LEFT_FORWARD_SPEED = 95;
static const int TURN_SPEED = 95;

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

void stopMotors() {
  motorControl(false, 0, false, 0);
}

void setup() {
  pinMode(PIN_STBY, OUTPUT);
  pinMode(PIN_PWM_RIGHT, OUTPUT);
  pinMode(PIN_PWM_LEFT, OUTPUT);
  pinMode(PIN_RIGHT_DIR, OUTPUT);
  pinMode(PIN_LEFT_DIR, OUTPUT);
  stopMotors();
  delay(2000);
}

void loop() {
  // Forward
  motorControl(true, RIGHT_FORWARD_SPEED, true, LEFT_FORWARD_SPEED);
  delay(1200);
  stopMotors();
  delay(800);

  // Backward
  motorControl(false, RIGHT_FORWARD_SPEED, false, LEFT_FORWARD_SPEED);
  delay(1200);
  stopMotors();
  delay(800);

  // Left pivot
  motorControl(true, TURN_SPEED, false, TURN_SPEED);
  delay(900);
  stopMotors();
  delay(800);

  // Right pivot
  motorControl(false, TURN_SPEED, true, TURN_SPEED);
  delay(900);
  stopMotors();
  delay(4000);
}
