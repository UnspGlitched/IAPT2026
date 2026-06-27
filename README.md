# Real-Time Vision-Based Gesture Control for an Elegoo Robot Car

## 1. Project Overview

This project implements a real-time vision-based gesture control system for an Elegoo Smart Robot Car Kit V4.0. A laptop webcam captures live video, MediaPipe detects hand landmarks, a trained machine-learning classifier recognises predefined hand gestures, and the recognised gesture is translated into a robot movement command.

The robot is controlled over Wi-Fi. The laptop sends commands to the ESP32 module on the robot, and the ESP32 forwards the command to the Arduino UNO. The Arduino UNO then drives the motors.

The main control pipeline is:

```text
Laptop webcam
→ OpenCV video capture
→ MediaPipe hand landmark detection
→ Feature extraction
→ Trained gesture classifier
→ Wi-Fi command
→ ESP32 Wi-Fi bridge
→ Arduino UNO serial command
→ Motor movement
```

## 2. Gesture Mapping

The trained model uses six gesture classes:

| Gesture Label | Gesture | Robot Command |
|---|---|---|
| 0 | Fist | Fist / sequence trigger |
| 1 | One finger | Forward |
| 2 | Two fingers | Backward |
| 3 | Three fingers | Left |
| 4 | Four fingers | Right |
| 5 | Open hand / five fingers | Stop |

The command characters used by the robot are:

| Command | Meaning |
|---|---|
| `F` | Move forward |
| `B` | Move backward |
| `L` | Turn left |
| `R` | Turn right |
| `S` | Stop |

## 3. Project Folder Structure

The project is organised as follows:

```text
IAPT Project/
│
├── arduino_uno/
│   ├── UNO_Gesture_Motor_Controller/
│   │   └── UNO_Gesture_Motor_Controller.ino
│   ├── UNO_Motor_Self_Test/
│   │   └── UNO_Motor_Self_Test.ino
│   └── UNO_USB_Serial_Motor_Test/
│       └── UNO_USB_Serial_Motor_Test.ino
│
├── esp32_wifi_bridge/
│   └── ESP32_Gesture_WiFi_Bridge/
│       └── ESP32_Gesture_WiFi_Bridge.ino
│
├── laptop/
│   ├── config.py
│   ├── gesture_features.py
│   ├── record_gesture_dataset.py
│   ├── train_gesture_classifier.py
│   ├── evaluate_saved_model.py
│   ├── evaluate_realtime_latency.py
│   ├── robot_reliability_test.py
│   ├── gesture_ml_realtime_control.py
│   ├── gesture_sequence_ml_control.py
│   ├── test_send_command.py
│   ├── check_install.py
│   ├── requirements.txt
│   ├── data/
│   ├── models/
│   └── results/
│
├── README.md
└── Project Description.md
```

## 4. Hardware Requirements

You need:

- Elegoo Smart Robot Car Kit V4.0
- Arduino UNO board from the robot kit
- ESP32 camera/Wi-Fi module from the robot kit
- Laptop with webcam
- USB cable for Arduino UNO
- USB-C cable for ESP32 camera module
- Robot battery charged
- Arduino IDE installed
- Python 3.11 installed

## 5. Software Requirements

The laptop Python code uses:

- OpenCV
- MediaPipe
- NumPy
- pandas
- scikit-learn
- joblib
- requests

These are installed through `requirements.txt`.

## 6. Uploading the Arduino UNO Motor Code

Open Arduino IDE and upload the UNO motor controller.

File:

```text
arduino_uno/UNO_Gesture_Motor_Controller/UNO_Gesture_Motor_Controller.ino
```

Arduino IDE settings:

```text
Board: Arduino Uno
Port: Arduino UNO COM port
```

Upload the code to the UNO.

This code makes the UNO listen for serial movement commands:

```text
F = forward
B = backward
L = left
R = right
S = stop
```

## 7. Uploading the ESP32 Wi-Fi Bridge Code

Open Arduino IDE and upload the ESP32 Wi-Fi bridge.

File:

```text
esp32_wifi_bridge/ESP32_Gesture_WiFi_Bridge/ESP32_Gesture_WiFi_Bridge.ino
```

Recommended Arduino IDE settings:

```text
Board: ESP32 Dev Module
Partition Scheme: Default
PSRAM: Disabled
Upload Speed: 115200 or 921600
CPU Frequency: 240 MHz
Flash Frequency: 40 MHz or 80 MHz
```

After uploading, move the ESP32 module out of `UPLOAD` mode and back to normal `RUN`, `CAM`, or communication mode.

Then power-cycle the robot:

```text
Turn robot OFF
Wait 2–3 seconds
Turn robot ON
```

The ESP32 should create this Wi-Fi network:

```text
SSID: ElegooGestureBot
Password: gesture123
Robot IP: 192.168.4.1
```

Windows may show `No Internet`. This is normal because the robot Wi-Fi is only used for local robot control.

## 8. Creating and Activating the Python Virtual Environment

Open PowerShell and go to the laptop folder:

```powershell
cd C:\Users\aidan\Desktop\IAPT Project\laptop
```

Create the virtual environment:

```powershell
py -3.11 -m venv .venv
```

If that does not work, use:

```powershell
python -m venv .venv
```

If PowerShell blocks activation, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

Activate the virtual environment:

```powershell
.\.venv\Scripts\Activate.ps1
```

When it is activated, the terminal should show:

```text
(.venv) PS C:\Users\aidan\Desktop\IAPT Project\laptop>
```

Install the required packages:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Check the installation:

```powershell
python check_install.py
```

## 9. Activating the Virtual Environment When Reopening the Project

Whenever you close PowerShell and reopen the project, you do not need to create the virtual environment again.

You only need to go to the laptop folder and activate it:

```powershell
cd C:\Users\aidan\Desktop\IAPT Project\laptop
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

Then you can run the Python scripts.

## 10. Testing the Robot Wi-Fi Command Link

Before using gesture control, connect your laptop Wi-Fi to:

```text
ElegooGestureBot
```

Then run:

```powershell
python test_send_command.py S
```

Expected output:

```text
200 {"ok":true,"move":"S"}
```

Keep the robot wheels lifted and test each movement:

```powershell
python test_send_command.py F --seconds 1
python test_send_command.py B --seconds 1
python test_send_command.py L --seconds 1
python test_send_command.py R --seconds 1
python test_send_command.py S
```

Expected movement:

```text
F = forward
B = backward
L = left
R = right
S = stop
```

If Python returns `200 OK` but the robot does not move, check that:

- the robot is switched on;
- the ESP32 is not left in upload mode;
- the UNO motor controller code is uploaded;
- the ESP32 Wi-Fi bridge code is uploaded;
- the robot battery is charged;
- the ESP32 module is seated correctly.

## 11. Recording the Gesture Dataset

Run the dataset recording script:

```powershell
python record_gesture_dataset.py --output data/gesture_dataset.csv
```

A camera window will open. Show each gesture clearly and press the matching key.

| Key | Gesture Label | Gesture |
|---|---|---|
| `0` | fist | Closed fist |
| `1` | forward | One finger |
| `2` | backward | Two fingers |
| `3` | left | Three fingers |
| `4` | right | Four fingers |
| `5` | stop | Open hand / five fingers |
| `space` | pause | Pause recording |
| `q` | quit | Save and exit |

Recommended collection process:

1. Show the gesture clearly.
2. Press the correct label key.
3. Hold the gesture for 20–30 seconds.
4. Slightly vary the hand angle, distance, and position.
5. Press `space` to pause.
6. Change to the next gesture.
7. Repeat for all six gestures.
8. Press `q` to save and exit.

The dataset is saved as:

```text
data/gesture_dataset.csv
```

A good dataset should contain roughly similar numbers of samples for each gesture. The final trained dataset used for this project contained around 60,000 samples, distributed almost evenly across the six classes.

## 12. Training the Gesture Classifier

Train the model using:

```powershell
python train_gesture_classifier.py --dataset data/gesture_dataset.csv --model models/gesture_classifier.joblib
```

This creates the trained classifier:

```text
models/gesture_classifier.joblib
```

The training script also prints classification metrics and saves model results.

## 13. Evaluating the Saved Model

Run:

```powershell
python evaluate_saved_model.py --dataset data/gesture_dataset.csv --model models/gesture_classifier.joblib
```

This creates evaluation files in:

```text
results/
```

Typical output files include:

```text
evaluation_metrics.json
evaluation_confusion_matrix.csv
evaluation_predictions.csv
```

These files are used to analyse:

- overall accuracy;
- precision;
- recall;
- F1-score;
- confusion matrix;
- incorrect predictions.

## 14. Testing Real-Time Latency

Run:

```powershell
python evaluate_realtime_latency.py --model models/gesture_classifier.joblib --seconds 30
```

This opens the camera and measures:

- frames per second;
- total frame processing latency;
- MediaPipe landmark detection latency;
- classifier latency;
- hand detection rate;
- prediction counts.

The robot is not controlled during this script. It is only for measuring real-time performance.

The results are saved in:

```text
results/realtime_latency_log.csv
results/realtime_latency_summary.json
```

## 15. Running Real-Time Gesture Robot Control

Before running:

1. Turn the robot on.
2. Make sure the ESP32 is in normal run mode, not upload mode.
3. Connect the laptop to `ElegooGestureBot`.
4. Activate the Python virtual environment.
5. Test a stop command using `test_send_command.py`.

Run:

```powershell
python gesture_ml_realtime_control.py --model models/gesture_classifier.joblib
```

The system will:

```text
Capture camera frames
Detect hand landmarks
Extract numerical features
Classify the gesture
Translate the class into a robot command
Send the command over Wi-Fi
Move the robotS
```

Keyboard controls:

```text
q = quit
x = emergency stop
```

Always test first with the wheels lifted.

## 16. Running Sequence Gesture Control

Sequence mode records five gestures and then executes them in order.

Run:

```powershell
python gesture_sequence_ml_control.py --model models/gesture_classifier.joblib
```

Sequence behaviour:

```text
Fist starts recording
The next five recognised gestures are stored
The five commands are sent to the robot one after another
Each command runs for around one second
The robot stops after the sequence
```

Example sequence:

```text
Fist
1 finger
3 fingers
1 finger
4 fingers
5 fingers
```

This executes:

```text
Forward
Left
Forward
Right
Stop
```

## 17. Robot Reliability Test

The robot reliability test sends each command multiple times and asks the user to confirm whether the robot performed the correct action.

Run:

```powershell
python robot_reliability_test.py --trials 10 --seconds 1
```

This creates:

```text
results/robot_reliability_test.csv
```

This file can be used to report command reliability.

## 18. Useful Full Command Sequence

Use this when starting from a fresh extracted project:

```powershell
cd C:\Users\aidan\Desktop\IAPT Project\laptop

py -3.11 -m venv .venv

Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip

python -m pip install -r requirements.txt

python check_install.py

python test_send_command.py S

python record_gesture_dataset.py --output data/gesture_dataset.csv

python train_gesture_classifier.py --dataset data/gesture_dataset.csv --model models/gesture_classifier.joblib

python evaluate_saved_model.py --dataset data/gesture_dataset.csv --model models/gesture_classifier.joblib

python evaluate_realtime_latency.py --model models/gesture_classifier.joblib --seconds 30

python gesture_ml_realtime_control.py --model models/gesture_classifier.joblib
```

Use this when reopening the project later:

```powershell
cd C:\Users\aidan\Desktop\IAPT Project\laptop

Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass

.\.venv\Scripts\Activate.ps1

python test_send_command.py S

python gesture_ml_realtime_control.py --model models/gesture_classifier.joblib
```

## 19. Troubleshooting

### Virtual environment activation does not work

Use:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### MediaPipe has no `solutions` attribute

Install the compatible MediaPipe version:

```powershell
python -m pip uninstall mediapipe -y
python -m pip install mediapipe==0.10.21
```

### Python command returns timeout

Check that:

- laptop is connected to `ElegooGestureBot`;
- robot is switched on;
- ESP32 Wi-Fi bridge is running;
- robot IP is `192.168.4.1`.

### Python returns `200 OK` but robot does not move

Check that:

- ESP32 is not left in upload mode;
- UNO motor code is uploaded;
- ESP32 Wi-Fi bridge code is uploaded;
- robot power is on;
- battery is charged;
- ESP32 is properly seated.

### Gesture predictions are unstable

Improve:

- lighting;
- hand distance from camera;
- background simplicity;
- number of training samples;
- consistency of gesture labels;
- confidence threshold if available.

## 20. Safety Notes

- Always test movement with wheels lifted first.
- Keep stop gesture easy to perform.
- Use `x` for emergency stop in the real-time scripts.
- Do not run backward movement near obstacles unless the space is clear.
- Keep the robot within reach during testing.
