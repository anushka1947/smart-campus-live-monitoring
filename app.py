import os
import tempfile
import time
import cv2
import streamlit as st

import config
from src.detector import PersonDetector
from src.entry_exit import EntryExitTracker
from src.motion import MotionDetector
from src.occupancy import check_occupancy, estimate_lights, check_lights_empty_room
from src.posture import classify_posture
from src.quality import compute_blur
from src.tracker_logic import TrackHistory

st.set_page_config(page_title="Smart Campus Live Monitoring", layout="wide")


def draw_overlay(frame, detections, postures, tracker, track_history):
    h, w = frame.shape[:2]
    line_c = tracker.line_coord
    orientation = tracker.orientation
    entry_dir = tracker.entry_direction

    # Draw boundary line and zone labels
    if orientation == "Horizontal" and line_c is not None:
        # Yellow dividing line
        cv2.line(frame, (0, line_c), (w, line_c), (0, 255, 255), 2)
        
        top_zone = "OUTSIDE" if "Top to Bottom" in entry_dir else "INSIDE"
        bot_zone = "INSIDE" if "Top to Bottom" in entry_dir else "OUTSIDE"
        
        # Zone banner text
        cv2.putText(frame, f"<< {top_zone} ZONE >>", (15, max(25, line_c - 12)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        cv2.putText(frame, f"<< {bot_zone} ZONE >>", (15, min(h - 10, line_c + 28)), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

    elif orientation == "Vertical" and line_c is not None:
        cv2.line(frame, (line_c, 0), (line_c, h), (0, 255, 255), 2)
        
        left_zone = "OUTSIDE" if "Left to Right" in entry_dir else "INSIDE"
        right_zone = "INSIDE" if "Left to Right" in entry_dir else "OUTSIDE"
        
        cv2.putText(frame, f"<< {left_zone} >>", (max(10, line_c - 130), 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
        cv2.putText(frame, f"<< {right_zone} >>", (min(w - 140, line_c + 15), 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)

    # Draw walking motion paths
    if track_history and hasattr(track_history, "history"):
        for tid, points in track_history.history.items():
            if len(points) > 1:
                for i in range(1, len(points)):
                    cv2.line(frame, points[i - 1], points[i], (0, 215, 255), 2)

    # Draw each detected person
    for det in detections:
        x1, y1, x2, y2 = det["bbox"]
        cx, cy = det["centroid"]
        tid = det["id"]
        posture = postures.get(tid, "unknown")
        conf = int(det.get("confidence", 0) * 100)

        # Real-time zone determination
        zone = tracker.get_zone((cx, cy))
        
        # Color coding: Green if INSIDE, Cyan if OUTSIDE
        box_color = (0, 255, 0) if zone == "INSIDE" else (255, 200, 0)

        # Bounding box
        cv2.rectangle(frame, (x1, y1), (x2, y2), box_color, 2)

        # Tag banner showing ID, posture, confidence, and OUTSIDE/INSIDE
        tag = f"ID:{tid} | {posture} | {zone}"
        (tw, th), _ = cv2.getTextSize(tag, cv2.FONT_HERSHEY_SIMPLEX, 0.45, 1)
        cv2.rectangle(frame, (x1, max(0, y1 - th - 6)), (x1 + tw + 6, y1), box_color, -1)
        cv2.putText(frame, tag, (x1 + 3, y1 - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1, cv2.LINE_AA)

        # Centroid target point
        cv2.circle(frame, (cx, cy), 5, (0, 0, 255), -1)
        cv2.circle(frame, (cx, cy), 8, (255, 255, 255), 1)
        cv2.putText(frame, f"({cx},{cy})", (cx + 8, cy + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (255, 255, 255), 1)

    return frame


# Sidebar settings
with st.sidebar:
    st.header("Controls & Settings")
    source_type = st.radio("Input Source", ["Webcam", "Video File"])

    video_file = None
    if source_type == "Video File":
        video_file = st.file_uploader("Upload video", type=["mp4", "avi", "mov", "mkv"])

    st.divider()
    st.subheader("Boundary Line & Door Setup")
    line_orientation = st.radio("Line Orientation", ["Horizontal", "Vertical"], horizontal=True)

    if line_orientation == "Horizontal":
        entry_direction = st.selectbox(
            "Which direction enters the room?",
           ["Bottom to Top (Entering)", "Top to Bottom (Entering)"]
        )
        slider_label = "Line Height Position (%)"
    else:
        entry_direction = st.selectbox(
            "Which direction enters the room?",
            ["Left to Right (Entering)", "Right to Left (Entering)"]
        )
        slider_label = "Line Width Position (%)"

    line_ratio = st.slider(slider_label, 0.05, 0.95, config.LINE_POSITION, 0.05)

    st.divider()
    st.subheader("Detection & Quality")
    conf_val = st.slider("Confidence", 0.1, 1.0, config.CONF_THRESH, 0.05)
    blur_val = st.slider("Blur threshold", 10.0, 300.0, config.BLUR_THRESHOLD, 10.0)
    motion_val = st.slider("Motion threshold", 500, 30000, config.MOTION_THRESHOLD, 500)

    start_clicked = st.button("Start Monitoring", type="primary", use_container_width=True)
    stop_clicked = st.button("Stop", use_container_width=True)


# Session state initialization
if "is_running" not in st.session_state:
    st.session_state.is_running = False

if start_clicked:
    st.session_state.is_running = True
    st.session_state.tracker = EntryExitTracker(
        orientation=line_orientation,
        entry_direction=entry_direction
    )
    st.session_state.motion = MotionDetector()
    st.session_state.history = TrackHistory()
    st.session_state.event_log = []

if stop_clicked:
    st.session_state.is_running = False
    st.rerun()

if "detector" not in st.session_state:
    with st.spinner("Loading YOLO model..."):
        st.session_state.detector = PersonDetector(conf=conf_val)


# UI Layout
st.title("Smart Campus Live Monitoring")

video_col, metrics_col = st.columns([3, 1])

with metrics_col:
    st.subheader("Live Stats")
    status_card = st.empty()
    present_card = st.empty()
    unique_card = st.empty()
    seated_card = st.empty()
    standing_card = st.empty()
    motion_card = st.empty()
    quality_card = st.empty()
    lights_alert = st.empty()

    st.subheader("Recent Activity")
    events_box = st.empty()

with video_col:
    video_display = st.empty()
    status_msg = st.empty()

if not st.session_state.is_running:
    status_msg.info("Adjust your boundary line settings in the sidebar and click 'Start Monitoring' to begin.")
    st.stop()


cap = None
temp_video_path = None

try:
    if source_type == "Webcam":
        cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not cap.isOpened():
            cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            st.error("Could not open webcam. Check device permissions.")
            st.session_state.is_running = False
            st.stop()
    else:
        if video_file is None:
            st.warning("Upload a video file to begin.")
            st.session_state.is_running = False
            st.stop()

        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4")
        tmp.write(video_file.read())
        temp_video_path = tmp.name
        tmp.close()

        cap = cv2.VideoCapture(temp_video_path)
        if not cap.isOpened():
            st.error("Failed to read video file.")
            st.session_state.is_running = False
            st.stop()

    detector = st.session_state.detector
    detector.conf = conf_val
    tracker = st.session_state.tracker
    motion_detector = st.session_state.motion
    history = st.session_state.history
    event_log = st.session_state.event_log

    # Main stream loop
    while st.session_state.is_running:
        start_time = time.time()
        ret, frame = cap.read()

        if not ret:
            if source_type == "Video File":
                status_msg.success("Video playback completed.")
            else:
                status_msg.error("Camera feed disconnected.")
            break

        # Resize for performance
        orig_h, orig_w = frame.shape[:2]
        if orig_w != config.RESIZE_WIDTH:
            scale = config.RESIZE_WIDTH / orig_w
            frame = cv2.resize(frame, (config.RESIZE_WIDTH, int(orig_h * scale)))

        # Update line settings dynamically from sidebar
        tracker.set_line_position(
            frame.shape,
            ratio=line_ratio,
            orientation=line_orientation,
            entry_direction=entry_direction
        )

        # Run detection & tracking
        detections = detector.detect_and_track(frame)
        history.update(detections)

        # Check line crossing events
        events = tracker.update(detections)
        event_log.extend(events)

        has_motion, motion_val_score = motion_detector.check_motion(frame, motion_val)
        is_clear, blur_score = compute_blur(frame, blur_val)
        seated, standing, postures = classify_posture(detections)
        room_status = check_occupancy(tracker.present_count)

        lights_on, avg_bright = estimate_lights(frame)
        lights_warning = check_lights_empty_room(tracker.present_count, lights_on)

        # Render visual overlay with trails and boundary
        annotated = draw_overlay(frame.copy(), detections, postures, tracker, history)
        rgb_frame = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
        video_display.image(rgb_frame, channels="RGB", use_container_width=True)

        # Update metrics
        status_card.metric("Room Status", room_status)
        present_card.metric("Currently Present", tracker.present_count)
        unique_card.metric("Unique Entries", tracker.unique_count)
        seated_card.metric("Seated", seated)
        standing_card.metric("Standing / Moving", standing)
        motion_card.metric("Motion", "Detected" if has_motion else "No motion")
        quality_card.metric("Frame Quality", "Clear" if is_clear else "Blurry", f"Var: {blur_score}")

        if lights_warning:
            lights_alert.warning(lights_warning)
        else:
            lights_alert.empty()

        recent = event_log[-5:] if event_log else ["No crossing events yet."]
        events_box.markdown("\n\n".join(recent))

        # Pace frame loop
        elapsed = time.time() - start_time
        delay = (1.0 / config.PROCESS_FPS) - elapsed
        if delay > 0:
            time.sleep(delay)

except Exception as err:
    st.error(f"Error during execution: {err}")
    st.session_state.is_running = False

finally:
    if cap is not None:
        cap.release()
    if temp_video_path and os.path.exists(temp_video_path):
        try:
            os.remove(temp_video_path)
        except OSError:
            pass
    st.session_state.is_running = False
