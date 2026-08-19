import cv2
import numpy as np
import config


class MotionDetector:
    def __init__(self, kernel_size=None):
        self.kernel_size = kernel_size or config.MOTION_BLUR_KERNEL
        self.prev_frame = None

    def check_motion(self, frame, threshold=None):
        thresh_val = threshold if threshold is not None else config.MOTION_THRESHOLD

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        blurred = cv2.GaussianBlur(gray, (self.kernel_size, self.kernel_size), 0)

        if self.prev_frame is None:
            self.prev_frame = blurred
            return False, 0.0

        diff = cv2.absdiff(self.prev_frame, blurred)
        _, mask = cv2.threshold(diff, 25, 255, cv2.THRESH_BINARY)
        mask = cv2.dilate(mask, None, iterations=2)

        score = float(np.count_nonzero(mask))
        self.prev_frame = blurred

        return score > thresh_val, score
