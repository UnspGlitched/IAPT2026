# Project Description

## Project Title

**Real-Time Vision-Based Gesture Control for a Mobile Robot**

## Overview

This project implements a real-time computer-vision and machine-learning system for controlling an Elegoo Smart Robot Car Kit V4.0 using hand gestures. The system uses a laptop webcam to capture live video, detects hand landmarks using MediaPipe, converts these landmarks into numerical feature vectors, classifies the gesture using a trained supervised machine-learning model, and sends the corresponding movement command to the robot over Wi-Fi.

The project integrates three main areas: computer vision, machine learning, and robotics. Computer vision is used to extract meaningful hand pose information from live video. Machine learning is used to classify the hand pose into a predefined gesture class. Robotics is used to convert the recognised class into physical robot movement through an ESP32 Wi-Fi bridge and an Arduino UNO motor controller.

## Aim

The aim of the project is to design and implement a real-time gesture recognition system that allows a mobile robot to respond to human hand gestures reliably and with low latency.

## Objectives

The main objectives are:

1. Capture real-time video from a laptop webcam using OpenCV.
2. Detect hand landmarks using MediaPipe Hands.
3. Extract numerical features from the detected hand landmarks.
4. Collect a labelled dataset of predefined gestures.
5. Train a supervised machine-learning classifier using the collected dataset.
6. Evaluate the trained model using accuracy, precision, recall, F1-score, and a confusion matrix.
7. Measure real-time latency and hand detection performance.
8. Send recognised gesture commands from the laptop to the robot through Wi-Fi.
9. Use the ESP32 module as a Wi-Fi bridge between the laptop and Arduino UNO.
10. Use the Arduino UNO to drive the robot motors according to received commands.
11. Implement both real-time direct control and sequence-based gesture control.

## System Architecture

The system is divided into four main layers.

### 1. Vision Layer

The vision layer runs on the laptop. It captures frames from the webcam using OpenCV and passes them to MediaPipe Hands. MediaPipe detects the hand and returns a set of hand landmarks. These landmarks describe the positions of key points on the wrist, palm, and fingers.

### 2. Feature Extraction Layer

The feature extraction layer converts raw MediaPipe landmarks into a machine-learning feature vector. Instead of training directly on images, the system trains on structured landmark features. This reduces computational complexity and makes the classifier faster and more suitable for real-time control.

The feature vector contains normalised numerical values derived from the detected hand pose. Normalisation is important because the hand may appear at different positions, distances, and scales in the camera frame.

### 3. Classification Layer

The classification layer uses a supervised machine-learning model trained on the collected gesture dataset. The model receives a feature vector and predicts one of six gesture classes:

| Class | Gesture | Meaning |
|---|---|---|
| 0 | Fist | Fist / sequence trigger |
| 1 | One finger | Forward |
| 2 | Two fingers | Backward |
| 3 | Three fingers | Left |
| 4 | Four fingers | Right |
| 5 | Open hand | Stop |

The trained classifier is saved as a Joblib model file so that it can be loaded later by the real-time control scripts.

### 4. Robot Control Layer

The robot control layer converts recognised gestures into movement commands. The laptop sends HTTP commands to the ESP32 over Wi-Fi. The ESP32 receives the command and forwards it to the Arduino UNO through serial communication. The Arduino UNO interprets the command and drives the motors.

The movement command set is:

| Command | Robot Behaviour |
|---|---|
| `F` | Move forward |
| `B` | Move backward |
| `L` | Turn left |
| `R` | Turn right |
| `S` | Stop |

## Data Collection

A labelled gesture dataset is collected using the `record_gesture_dataset.py` script. The user performs each gesture in front of the camera and presses the corresponding keyboard label. Each recorded sample contains the extracted hand landmark features and the associated class label.

The dataset is stored as a CSV file:

```text
data/gesture_dataset.csv
```

The final dataset used in the project contains more than 60,000 samples across six gesture classes. The distribution is approximately balanced, with around 10,000 samples per class. A balanced dataset is important because it prevents the classifier from becoming biased toward one gesture class.

## Model Training

The model is trained using the `train_gesture_classifier.py` script. The script loads the labelled dataset, splits it into training and testing subsets, trains the classifier, and reports classification performance.

The trained model is saved as:

```text
models/gesture_classifier.joblib
```

The model is then reused by the real-time control scripts without retraining.

## Model Results

The trained classifier achieved a test accuracy of approximately 99.62% on the updated dataset. The test set contained 15,041 samples. The results show that the classifier can distinguish the six gesture classes with high reliability.

The per-class metrics show that all gestures achieved high precision, recall, and F1-score. The confusion matrix showed that most predictions were concentrated along the diagonal, meaning that the majority of gestures were classified correctly. The small number of misclassifications mostly occurred between visually similar finger-count gestures, such as backward, left, right, and stop.

## Real-Time Performance

The real-time latency script measures the performance of the live system without moving the robot. It records the number of processed frames, estimated frames per second, MediaPipe processing time, classifier time, total frame latency, and hand detection rate.

The updated real-time latency results showed approximately:

```text
10.73 FPS
84.76 ms mean total frame latency
30.09 ms mean MediaPipe latency
55.62 ms mean classifier latency
89.72% hand detection rate
```

This performance is suitable for a real-time robot-control prototype. Although it is not as fast as a game controller, it is responsive enough for gesture-based mobile robot movement.

## Real-Time Control Mode

The real-time control script loads the trained classifier and continuously processes camera frames. When a gesture is recognised, the corresponding command is sent to the robot.

The direct control pipeline is:

```text
Camera frame
→ MediaPipe landmarks
→ Feature vector
→ ML classifier
→ Gesture class
→ Movement command
→ Wi-Fi request
→ ESP32 bridge
→ Arduino UNO
→ Motors
```

This mode is used for immediate robot movement.

## Sequence Control Mode

The sequence control mode allows the user to record a short command sequence through gestures. A fist starts the recording process. The next five recognised gestures are stored as a sequence. After the fifth gesture, the commands are executed one after another with a delay of around one second per command.

This mode demonstrates that the system can be extended beyond direct teleoperation into simple gesture-programmed robot behaviour.

Example:

```text
Fist
1 finger
3 fingers
1 finger
4 fingers
5 fingers
```

This corresponds to:

```text
Start recording
Forward
Left
Forward
Right
Stop
```

## Arduino UNO Role

The Arduino UNO is responsible for low-level motor control. It receives simple command characters and translates them into motor actions. This separation keeps the Arduino code simple and reliable. The UNO does not perform computer vision or machine learning. Its task is to control the motors safely and consistently.

## ESP32 Role

The ESP32 acts as the communication bridge between the laptop and the Arduino UNO. It creates a Wi-Fi network called `ElegooGestureBot`. The laptop connects to this network and sends HTTP requests such as:

```text
http://192.168.4.1/cmd?move=F
```

The ESP32 receives the request and forwards the command character to the UNO over serial communication.

## Laptop Role

The laptop performs the computationally expensive tasks:

- video capture;
- hand landmark detection;
- feature extraction;
- gesture classification;
- command decision-making;
- Wi-Fi communication.

This design is practical because the laptop has more processing power than the Arduino UNO or ESP32. It also allows the robot to remain lightweight while still using machine-learning-based perception.

## Safety Features

The project includes several safety features:

- no hand detected results in stop behaviour;
- stop command is easy to perform;
- manual emergency stop key is available in the Python scripts;
- Arduino code includes command timeout behaviour;
- movement can be tested with the wheels lifted;
- backward movement should be tested carefully because the robot has no rear obstacle detection in this setup.

## Main Technical Contribution

The main technical contribution is the integration of a computer-vision gesture classifier with a real mobile robot. The project is not only a gesture-recognition script and not only a robot-control program. It combines perception, classification, communication, and actuation into one working real-time system.

The system demonstrates how a machine-learning model can be trained from MediaPipe landmark features and used to control a physical robot through a wireless command pipeline.

## Limitations

The project has some limitations:

- hand detection depends on lighting and camera quality;
- similar finger-count gestures can occasionally be confused;
- the robot depends on stable Wi-Fi communication;
- the ESP32 must be in normal run mode rather than upload mode;
- the system was mainly trained on one user's hand gestures;
- real-world movement accuracy depends on battery level, floor friction, and motor calibration;
- backward movement has no rear obstacle detection.

## Future Improvements

Possible future improvements include:

- collecting data from multiple users;
- improving robustness under different lighting and backgrounds;
- adding confidence-threshold behaviour for safer control;
- adding rear obstacle detection before moving backward;
- using gesture smoothing to reduce flickering predictions;
- adding a graphical interface for recording and training;
- improving latency by optimising the classifier and MediaPipe settings;
- adding more complex gestures;
- adding autonomous obstacle avoidance during gesture control;
- storing and replaying longer gesture command sequences.

## Final Outcome

The final system successfully performs real-time vision-based gesture recognition and robot control. It captures live video, detects hand landmarks, classifies gestures using a trained machine-learning model, sends commands over Wi-Fi, and moves the robot accordingly.

The trained model achieved high classification accuracy, and the real-time performance was suitable for a practical mobile robot demonstration.
