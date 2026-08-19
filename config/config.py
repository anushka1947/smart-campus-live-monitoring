# Default configuration parameters

MODEL_NAME = "yolo11n.pt"
CONF_THRESH = 0.40
PERSON_CLASS_ID = 0
TRACKER_TYPE = "bytetrack.yaml"

# Virtual line position as a fraction of frame height (0.5 = middle)
LINE_POSITION = 0.50
CROSSING_MARGIN = 10
CROSSING_COOLDOWN = 15

# Quality & motion thresholds
BLUR_THRESHOLD = 100.0
MOTION_THRESHOLD = 5000
MOTION_BLUR_KERNEL = 21

# Aspect ratio threshold for seated/standing estimation (H / W)
SEATED_RATIO_THRESH = 1.5

# Average grayscale brightness threshold for room lighting check
LIGHTS_ON_THRESH = 80

# Processing settings
PROCESS_FPS = 8
RESIZE_WIDTH = 640
