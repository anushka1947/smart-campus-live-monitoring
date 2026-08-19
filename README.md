# Smart Campus Live Monitoring

This project is a real-time computer vision system used to monitor people inside a room. It works with both a webcam and a video file.

The system processes the video frame by frame and shows the results on a Streamlit dashboard.

## Features

* Person detection using YOLO11n
* Person tracking using ByteTrack
* Entry and exit detection
* Currently present people count
* Unique entries count
* Motion detection
* Seated and standing estimation
* Clear or blurry frame detection
* Room occupied or empty status
* Lights ON detection when the room is empty

## Project Structure

```text
Project_ICloud/
├── app.py
├── config.py
├── requirements.txt
├── README.md
├── TECHNICAL_ANSWERS.md
│
├── src/
│   ├── detector.py
│   ├── entry_exit.py
│   ├── motion.py
│   ├── quality.py
│   ├── posture.py
│   ├── occupancy.py
│   └── tracker_logic.py
│
└── sample/
    ├── generate_test_video.py
    ├── test_walkthrough.mp4
    └── README.md
```

## Installation

Create a virtual environment:

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

Install the required libraries:

```bash
pip install -r requirements.txt
```

YOLO11n model weights will be downloaded automatically when the application runs for the first time.

## Run the Project

Use this command:

```bash
streamlit run app.py
```

The application will open in your browser.

## How to Use

### Webcam

Select **Webcam** from the sidebar and start monitoring.

### Video File

Select **Video File**, upload an MP4 video and start monitoring.

The video is processed frame by frame instead of loading the complete video at once.

## Entry and Exit Detection

A virtual line is placed near the room entrance.

When a person moves from outside to inside:

* Entry is detected
* Currently Present increases
* The person's tracking ID is added to Unique Entries

When a person moves from inside to outside:

* Exit is detected
* Currently Present decreases

A cooldown is used to avoid counting the same crossing multiple times.

## Person Tracking

YOLO11n detects people and ByteTrack assigns tracking IDs.

The tracking ID helps the system follow the same person between frames.

## Motion Detection

The current frame is compared with the previous frame using OpenCV.

If enough difference is found, the system displays **Motion Detected**. Otherwise, it displays **No Motion**.

## Frame Quality

The system uses Laplacian variance to check image sharpness.

It displays:

* Clear
* Blurry

## Seated and Standing

The system uses the height and width of a person's bounding box to estimate their posture.

It displays the number of:

* Seated people
* Standing/Moving people

This is a simple estimation and may not always be accurate.

## Room Status

If people are present, the room is shown as **Occupied**.

If no people are present, the room is shown as **Empty**.

The system can also give a warning when the room is empty but the lights appear to be ON.

## Limitations

* Tracking IDs may change if a person is hidden or leaves the camera view.
* Unique people counting may be affected if ByteTrack changes an ID.
* Seated and standing detection is an approximate method.
* Poor lighting or blurry video can reduce detection accuracy.
* The system works best when the entrance and virtual line are clearly visible.

## Technologies Used

* Python
* OpenCV
* YOLO11n
* ByteTrack
* Streamlit
* NumPy

## Run Command

```bash
streamlit run app.py
```
