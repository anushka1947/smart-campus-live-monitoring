class TrackHistory:
    def __init__(self, max_len=30):
        self.max_len = max_len
        self.history = {}

    def update(self, detections):
        seen_ids = set()
        for d in detections:
            tid = d["id"]
            seen_ids.add(tid)
            if tid not in self.history:
                self.history[tid] = []
            self.history[tid].append(d["centroid"])
            if len(self.history[tid]) > self.max_len:
                self.history[tid].pop(0)

        # Drop stale tracks
        for tid in list(self.history.keys()):
            if tid not in seen_ids:
                del self.history[tid]
