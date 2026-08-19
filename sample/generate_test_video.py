import cv2
import numpy as np
from ultralytics import YOLO


def generate_synthetic_video(output_path="sample/test_walkthrough.mp4", duration_sec=10, fps=15):
    # Load sample image with real humans
    bus_img = cv2.imread("sample/bus.jpg")
    if bus_img is None:
        print("Error: sample/bus.jpg not found")
        return

    # Detect persons in bus image to crop a high-confidence person
    model = YOLO("yolo11n.pt")
    res = model(bus_img, classes=[0], verbose=False)[0]

    if res.boxes is None or len(res.boxes) == 0:
        print("No person detected in sample image")
        return

    # Extract the best person crop
    box = res.boxes[0].xyxy[0].cpu().numpy().astype(int)
    x1, y1, x2, y2 = box
    person_crop = bus_img[y1:y2, x1:x2]

    # Target video specs
    vw, vh = 640, 480
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    out = cv2.VideoWriter(output_path, fourcc, fps, (vw, vh))

    # Resize person to realistic room scale
    pw = 110
    ph = int(person_crop.shape[0] * (pw / person_crop.shape[1]))
    person_resized = cv2.resize(person_crop, (pw, ph))

    total_frames = duration_sec * fps
    half_frames = total_frames // 2

    for f in range(total_frames):
        # Clean room background
        frame = np.ones((vh, vw, 3), dtype=np.uint8) * 235
        # Floor border
        cv2.line(frame, (0, 360), (vw, 360), (200, 200, 200), 1)

        if f < half_frames:
            # Person 1 enters: moves top to bottom (y: 20 -> 260)
            py = int(20 + (f / half_frames) * 240)
            px = 260
        else:
            # Person 1 exits: moves bottom to top (y: 260 -> 20)
            f_rel = f - half_frames
            py = int(260 - (f_rel / half_frames) * 240)
            px = 260

        # Overlay person crop onto room background
        y_end = min(vh, py + ph)
        x_end = min(vw, px + pw)
        crop_h = y_end - py
        crop_w = x_end - px

        if crop_h > 0 and crop_w > 0:
            frame[py:y_end, px:x_end] = person_resized[:crop_h, :crop_w]

        out.write(frame)

    out.release()
    print(f"Generated realistic test walkthrough video: {output_path}")


if __name__ == "__main__":
    generate_synthetic_video()
