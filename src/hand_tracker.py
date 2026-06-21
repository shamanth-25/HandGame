import math
import time
import os
import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
import settings

class LowPassFilter:
    """A simple first-order low-pass filter."""
    def __init__(self, alpha: float):
        self.__alpha = alpha
        self.__y: float | None = None

    def __call__(self, x: float, alpha: float | None = None) -> float:
        if alpha is not None:
            self.__alpha = alpha
        if self.__y is None:
            self.__y = x
        else:
            self.__y = self.__alpha * x + (1.0 - self.__alpha) * self.__y
        if self.__y is None:
            return x
        return self.__y

    def last_value(self) -> float | None:
        return self.__y

    def reset(self):
        self.__y = None


class OneEuroFilter:
    """One Euro Filter for noise reduction with adaptive cutoff frequency."""
    def __init__(self, freq: float, mincutoff: float = 1.0, beta: float = 0.0, dcutoff: float = 1.0):
        self.__freq = freq
        self.__mincutoff = mincutoff
        self.__beta = beta
        self.__dcutoff = dcutoff
        self.__x = LowPassFilter(self.__alpha(mincutoff))
        self.__dx = LowPassFilter(self.__alpha(dcutoff))
        self.__lasttime: float | None = None

    def __alpha(self, cutoff: float) -> float:
        te = 1.0 / self.__freq
        tau = 1.0 / (2.0 * math.pi * cutoff)
        return 1.0 / (1.0 + tau / te)

    def __call__(self, x: float, timestamp: float | None = None) -> float:
        # Estimate the frequency if timestamp is provided
        if timestamp is not None and self.__lasttime is not None:
            dt = timestamp - self.__lasttime
            if dt > 0:
                self.__freq = 1.0 / dt
        self.__lasttime = timestamp

        # Estimate the raw derivative of the input signal
        prev_x = self.__x.last_value()
        dx = 0.0 if prev_x is None else (x - prev_x) * self.__freq
        edx = self.__dx(dx, self.__alpha(self.__dcutoff))

        # Update the cutoff frequency based on velocity
        cutoff = self.__mincutoff + self.__beta * abs(edx)

        # Filter the input signal
        return self.__x(x, self.__alpha(cutoff))

    def reset(self):
        self.__x.reset()
        self.__dx.reset()
        self.__lasttime = None


class OneEuroFilter2D:
    """2D wrapper for the One Euro Filter to smooth coordinates."""
    def __init__(self, freq: float, mincutoff: float = 1.0, beta: float = 0.0, dcutoff: float = 1.0):
        self.filter_x = OneEuroFilter(freq, mincutoff, beta, dcutoff)
        self.filter_y = OneEuroFilter(freq, mincutoff, beta, dcutoff)

    def __call__(self, x: float, y: float, timestamp: float | None = None) -> tuple[float, float]:
        smoothed_x = self.filter_x(x, timestamp)
        smoothed_y = self.filter_y(y, timestamp)
        return smoothed_x, smoothed_y

    def reset(self):
        self.filter_x.reset()
        self.filter_y.reset()


class HandTracker:
    """Manages hand detection and finger tracking using modern MediaPipe Tasks API."""
    
    # Skeletal connections between the 21 landmarks
    HAND_CONNECTIONS = [
        (0, 1), (1, 2), (2, 3), (3, 4),      # Thumb
        (5, 6), (6, 7), (7, 8),              # Index finger
        (9, 10), (10, 11), (11, 12),         # Middle finger
        (13, 14), (14, 15), (15, 16),        # Ring finger
        (17, 18), (18, 19), (19, 20),        # Pinky
        (0, 5), (5, 9), (9, 13), (13, 17), (0, 17) # Palm/Wrist base
    ]

    def __init__(self):
        # Resolve path to the pre-downloaded hand landmarker model at project root
        model_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "hand_landmarker.task")
        
        # Configure the landmarker Options
        base_options = python.BaseOptions(model_asset_path=model_path)
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            num_hands=settings.MP_MAX_NUM_HANDS,
            min_hand_detection_confidence=settings.MP_MIN_DETECTION_CONFIDENCE,
            min_hand_presence_confidence=settings.MP_MIN_TRACKING_CONFIDENCE
        )
        
        # Create detector instance
        self.detector = vision.HandLandmarker.create_from_options(options)

        # Initialize the One Euro Filter
        self.filter = OneEuroFilter2D(
            freq=30.0,
            mincutoff=settings.ONE_EURO_FC_MIN,
            beta=settings.ONE_EURO_BETA,
            dcutoff=settings.ONE_EURO_D_CUTOFF
        )
        self.was_detected = False

    def process_frame(self, frame: np.ndarray) -> tuple[bool, tuple[float, float] | None, list]:
        """
        Processes a single camera frame to extract the index finger coordinate.
        Returns:
            - detected (bool): True if hand is detected, False otherwise
            - smoothed_coord (tuple): (x, y) smoothed normalized coordinate or None
            - landmarks_list (list): MediaPipe hand landmarks or empty list
        """
        # Downscale frame for faster processing and lower latency
        small_frame = cv2.resize(frame, (settings.PROCESS_WIDTH, settings.PROCESS_HEIGHT))
        
        # Convert BGR (OpenCV format) to RGB (MediaPipe format)
        rgb_frame = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)

        # Convert to MediaPipe Image object
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)

        # Run Hand Landmarker Tasks detection
        results = self.detector.detect(mp_image)

        detected = False
        smoothed_coords = None
        landmarks_list = []

        # results.hand_landmarks is a list of hand detections containing 21 landmarks
        if results.hand_landmarks:
            detected = True
            landmarks_list = results.hand_landmarks
            
            # Track the first detected hand
            hand_landmarks = results.hand_landmarks[0]
            
            # Extract Index Finger Tip (Landmark Index 8)
            index_tip = hand_landmarks[8]
            
            raw_coords = (index_tip.x, index_tip.y)
            
            # Apply One Euro Filter
            smoothed_coords = self.filter(raw_coords[0], raw_coords[1], time.time())
            self.was_detected = True
        else:
            # Reset filter when hand is lost to prevent jump transitions upon re-detection
            if self.was_detected:
                self.filter.reset()
                self.was_detected = False

        return detected, smoothed_coords, landmarks_list

    def draw_landmarks(self, frame: np.ndarray, landmarks_list: list) -> np.ndarray:
        """
        Draws custom, glowing neon-styled hand landmarks on the frame using OpenCV.
        Matches the overall neon styling of the game.
        """
        if not landmarks_list:
            return frame

        annotated_frame = frame.copy()
        h, w, _ = annotated_frame.shape

        for hand_landmarks in landmarks_list:
            # Scale normalized coordinates to original frame pixel values
            pts = [(int(lm.x * w), int(lm.y * h)) for lm in hand_landmarks]

            # 1. Draw Neon Skeleton lines (Neon Green)
            for start, end in self.HAND_CONNECTIONS:
                if start < len(pts) and end < len(pts):
                    cv2.line(
                        annotated_frame, 
                        pts[start], 
                        pts[end], 
                        (120, 255, 0), # BGR Neon Green
                        2
                    )

            # 2. Draw Joints (Neon Cyan rings with white cores)
            for pt in pts:
                # White core dot
                cv2.circle(annotated_frame, pt, 3, (255, 255, 255), -1)
                # Outer cyan ring
                cv2.circle(annotated_frame, pt, 5, (255, 240, 0), 1) # BGR Cyan

        return annotated_frame

    def close(self):
        """Closes the MediaPipe Detector resource."""
        self.detector.close()
