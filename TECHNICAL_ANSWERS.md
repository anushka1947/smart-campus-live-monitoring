# Technical Assessment — Written Responses

### Question 1: How would you scale this from one camera to 500 cameras? Where would it break first?

The first problem would be the processing power needed to run YOLO on 500 video streams at the same time. I would process cameras using multiple GPU-based workers instead of a single system. The camera streams and detection results can also be handled separately so the system can scale when more cameras are added.

### Question 2: How would you avoid double-counting or losing a person if they briefly leave the camera view?

ByteTrack can maintain the same tracking ID when a person disappears for a short time. For longer gaps, I would use Person Re-Identification (Re-ID) to compare the person's visual features with recently lost tracks. If a match is found, the old identity can be reused instead of counting the person again.

### Question 3: How would you handle a camera feed that is consistently blurry or poor quality?

I would continuously check the frame quality using the blur score. If the camera remains blurry for some time, I would flag the camera and show a warning instead of stopping the complete system. The results from that camera can also be marked as low confidence so they are not treated as fully reliable.
