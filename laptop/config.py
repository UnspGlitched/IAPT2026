"""
Laptop-side configuration for the ELEGOO gesture-control pipeline.
"""

ROBOT_BASE_URL = "http://192.168.4.1"

# Camera index. 
CAMERA_INDEX = 0

# How often to refresh the currently active command.
COMMAND_HEARTBEAT_SECONDS = 0.25

# HTTP timeout so Python does not freeze if Wi-Fi drops.
HTTP_TIMEOUT_SECONDS = 0.15

# Debounce: command must be detected for this many frames before changing.
STABLE_FRAMES_REQUIRED = 4

FINGER_COUNT_TO_COMMAND = {
    0: "S",  # fist = record
    1: "F",  # one finger = forward
    2: "B",  # two fingers = backwards
    3: "L",  # three fingers = left
    4: "R",  # four fingers = right
    5: "S", # five fingers = stop
}

ENABLE_BACKWARD_GESTURE = False
if ENABLE_BACKWARD_GESTURE:
    FINGER_COUNT_TO_COMMAND[4] = "B"
    
# MediaPipe hand detection settings.
MIN_DETECTION_CONFIDENCE = 0.65
MIN_TRACKING_CONFIDENCE = 0.65