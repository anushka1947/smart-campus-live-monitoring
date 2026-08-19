# Default configuration parameters

MODEL_NAME = "yolo11n.pt"
CONF_THRESH = 0.40
PERSON_CLASS_ID = 0
TRACKER_TYPE = "bytetrack.yaml"

# Virtual line position as a fraction of frame height
# 0.75 = line at 75% of frame height
LINE_POSITION = 0.75

# Line buffer / hysteresis
LINE_BUFFER = 5

# Crossing cooldown
CROSSING_COOLDOWN = 3

# Keep recent entry/exit events
MAX_RECENT_EVENTS = 100

# If a tracked person is missing for these many frames,
# remove them from Currently Present
MAX_MISSED_FRAMES = 20

# Try to reconnect a new ByteTrack ID
# with a recently lost person
ID_REASSIGN_MAX_MISSED = 10

# Maximum pixel distance for ID reassignment
ID_REASSIGN_MAX_DISTANCE = 80


# Quality & motion thresholds

BLUR_THRESHOLD = 100.0
MOTION_THRESHOLD = 5000
MOTION_BLUR_KERNEL = 21


# Aspect ratio threshold for seated/standing estimation (H / W)

SEATED_RATIO_THRESH = 1.8


# Average grayscale brightness threshold
# for room lighting check

LIGHTS_ON_THRESH = 80


# Processing settings

PROCESS_FPS = 8
RESIZE_WIDTH = 640