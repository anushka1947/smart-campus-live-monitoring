import cv2
import config


def compute_blur(frame, threshold=None):
    thresh = threshold if threshold is not None else config.BLUR_THRESHOLD
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    variance = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    return variance >= thresh, round(variance, 1)
