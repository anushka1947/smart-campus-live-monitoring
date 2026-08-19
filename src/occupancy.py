import cv2
import numpy as np
import config


def check_occupancy(present_count):
    return "Occupied" if present_count > 0 else "Empty"


def estimate_lights(frame, threshold=None):
    thresh = threshold or config.LIGHTS_ON_THRESH
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    avg_brightness = float(np.mean(gray))
    return avg_brightness > thresh, round(avg_brightness, 1)


def check_lights_empty_room(present_count, lights_on):
    if present_count == 0 and lights_on:
        return "Warning: Lights appear ON while room is empty"
    return None
