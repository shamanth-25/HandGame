import threading
import time
import cv2
import numpy as np
from hand_tracker import HandTracker
import settings

class CameraManager:
    """Manages the webcam capture and hand tracking in a separate background thread."""
    def __init__(self, cam_index: int = 0):
        self.cam_index = settings.CAM_INDEX if cam_index is None else cam_index
        self.cap = None
        self.tracker = None
        self.running = False
        self.thread = None
        self.lock = threading.Lock()

        # Shared State variables (thread-safe)
        self.latest_frame = None
        self.latest_coords = None
        self.is_hand_detected = False
        self.latest_landmarks: list = []
        self.is_connected = False
        self.has_error = False
        self.error_message = ""

    def start(self):
        """Starts the background acquisition and tracking thread."""
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self._run_loop, name="CameraTrackingThread", daemon=True)
        self.thread.start()

    def stop(self):
        """Stops the thread and releases the webcam."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=1.0)
        self._release_camera()
        if self.tracker:
            self.tracker.close()
            self.tracker = None

    def get_state(self) -> tuple[bool, tuple[float, float] | None, list, np.ndarray | None, bool, str]:
        """
        Returns a thread-safe snapshot of the current tracking state.
        Returns:
            - is_hand_detected (bool)
            - latest_coords (tuple[float, float] or None): smoothed coordinates (x, y)
            - latest_landmarks (list): MediaPipe hands landmarks
            - latest_frame (np.ndarray or None): flipped, resized/original camera frame
            - is_connected (bool): status of webcam connection
            - error_message (str): description of any camera errors
        """
        with self.lock:
            return (
                self.is_hand_detected,
                self.latest_coords,
                self.latest_landmarks,
                self.latest_frame,
                self.is_connected,
                self.error_message
            )

    def _release_camera(self):
        with self.lock:
            if self.cap:
                self.cap.release()
                self.cap = None
            self.is_connected = False

    def _run_loop(self):
        """Worker function for the background thread."""
        self.tracker = HandTracker()

        while self.running:
            if not self.cap or not self.cap.isOpened():
                # Attempt connection
                self._release_camera()
                with self.lock:
                    self.is_connected = False
                    self.error_message = f"Connecting to camera {self.cam_index}..."
                
                cap = cv2.VideoCapture(self.cam_index)
                cap.set(cv2.CAP_PROP_FRAME_WIDTH, settings.CAM_WIDTH)
                cap.set(cv2.CAP_PROP_FRAME_HEIGHT, settings.CAM_HEIGHT)
                
                if cap.isOpened():
                    self.cap = cap
                    with self.lock:
                        self.is_connected = True
                        self.error_message = ""
                        self.has_error = False
                else:
                    with self.lock:
                        self.has_error = True
                        self.error_message = f"Webcam not found at index {self.cam_index}. Check connection."
                    time.sleep(settings.RECONNECT_INTERVAL)
                    continue

            # Read frame
            ret, frame = self.cap.read()
            if not ret or frame is None:
                # Camera read failed / disconnected
                self._release_camera()
                with self.lock:
                    self.has_error = True
                    self.error_message = "Webcam disconnected or failed to read frame."
                time.sleep(settings.RECONNECT_INTERVAL)
                continue

            # Process frame:
            # 1. Flip horizontally so coordinates match player direction (mirror effect)
            frame_flipped = cv2.flip(frame, 1)

            # 2. Track hand
            detected, coords, landmarks = self.tracker.process_frame(frame_flipped)

            # 3. Create annotated frame for display/preview
            annotated_frame = None
            if detected and landmarks:
                annotated_frame = self.tracker.draw_landmarks(frame_flipped, landmarks)
            else:
                annotated_frame = frame_flipped

            # 4. Resize preview frame to speed up Pygame rendering
            # Renders as a thumbnail on HUD (e.g. 160x120 or 200x150)
            preview_frame = cv2.resize(annotated_frame, (160, 120))
            # Convert OpenCV frame (BGR) to RGB for Pygame
            preview_frame_rgb = cv2.cvtColor(preview_frame, cv2.COLOR_BGR2RGB)

            # Update shared state
            with self.lock:
                self.is_hand_detected = detected
                self.latest_coords = coords
                self.latest_landmarks = landmarks
                self.latest_frame = preview_frame_rgb
                self.is_connected = True
                self.error_message = ""
                self.has_error = False

            # Limit thread speed slightly (approx. 30-40 iterations per second to match camera feed, saving CPU)
            time.sleep(0.01)
