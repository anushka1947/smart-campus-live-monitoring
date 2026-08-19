from ultralytics import YOLO
import config


class PersonDetector:
    def __init__(self, model_name=None, conf=None):
        self.conf = conf or config.CONF_THRESH
        self.model = YOLO(model_name or config.MODEL_NAME)
        self._fallback_id = 1

    def detect_and_track(self, frame):
        results = self.model.track(
            frame,
            persist=True,
            tracker=config.TRACKER_TYPE,
            conf=self.conf,
            classes=[config.PERSON_CLASS_ID],
            verbose=False,
        )

        if not results or results[0].boxes is None or len(results[0].boxes) == 0:
            return []

        boxes = results[0].boxes
        xyxy = boxes.xyxy.cpu().numpy()
        confs = boxes.conf.cpu().numpy()

        if boxes.id is not None:
            track_ids = boxes.id.cpu().numpy().astype(int)
        else:
            # Fallback IDs if tracker is still initializing
            track_ids = list(range(self._fallback_id, self._fallback_id + len(xyxy)))
            self._fallback_id += len(xyxy)

        detections = []
        for i in range(len(track_ids)):
            x1, y1, x2, y2 = map(int, xyxy[i])
            cx = (x1 + x2) // 2
            cy = (y1 + y2) // 2
            w = max(1, x2 - x1)
            h = max(1, y2 - y1)

            detections.append({
                "id": int(track_ids[i]),
                "bbox": (x1, y1, x2, y2),
                "centroid": (cx, cy),
                "confidence": float(confs[i]),
                "width": w,
                "height": h,
            })

        return detections
