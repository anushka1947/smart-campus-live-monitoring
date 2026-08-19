import config


def classify_posture(persons, threshold=None):
    thresh = threshold or config.SEATED_RATIO_THRESH
    seated_count = 0
    standing_count = 0
    labels = {}

    for p in persons:
        tid = p["id"]
        w = p["width"]
        h = p["height"]

        if w <= 0:
            labels[tid] = "unknown"
            continue

        ratio = h / w
        if ratio < thresh:
            seated_count += 1
            labels[tid] = "seated"
        else:
            standing_count += 1
            labels[tid] = "standing"

    return seated_count, standing_count, labels
