from __future__ import annotations

import threading
import time

import mediapipe as mp
import numpy as np
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

from .config import TrackingConfig
from .geometry import Point


class HandTracker:
    def __init__(self, config: TrackingConfig) -> None:
        if not config.model_path.is_file():
            raise FileNotFoundError(f"Hand model not found: {config.model_path}")

        self.config = config
        self._lock = threading.Lock()
        self._points: tuple[Point, ...] | None = None
        self._result_at = 0.0
        self._submitted_at = 0.0
        self._timestamp_ms = 0
        self._busy = False
        self._image: mp.Image | None = None

        options = vision.HandLandmarkerOptions(
            base_options=python.BaseOptions(model_asset_path=str(config.model_path)),
            running_mode=vision.RunningMode.LIVE_STREAM,
            num_hands=1,
            min_hand_detection_confidence=config.detection_confidence,
            min_hand_presence_confidence=config.presence_confidence,
            min_tracking_confidence=config.tracking_confidence,
            result_callback=self._on_result,
        )
        self._detector = vision.HandLandmarker.create_from_options(options)

    def submit(self, rgb_frame: np.ndarray) -> None:
        now = time.monotonic()
        with self._lock:
            if self._busy and now - self._submitted_at > self.config.stale_after_seconds:
                self._busy = False
            if self._busy or now - self._submitted_at < 1 / self.config.inference_fps:
                return
            self._busy = True
            self._submitted_at = now

        self._timestamp_ms = max(self._timestamp_ms + 1, int(now * 1000))
        self._image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb_frame)
        try:
            self._detector.detect_async(self._image, self._timestamp_ms)
        except Exception:
            with self._lock:
                self._busy = False
            raise

    def latest(self) -> tuple[Point, ...] | None:
        with self._lock:
            if time.monotonic() - self._result_at > self.config.stale_after_seconds:
                return None
            return self._points

    def _on_result(self, result, output_image, timestamp_ms: int) -> None:
        del output_image, timestamp_ms
        with self._lock:
            if result.hand_landmarks:
                hand = result.hand_landmarks[0]
                self._points = tuple((landmark.x, landmark.y) for landmark in hand)
            else:
                self._points = None
            self._result_at = time.monotonic()
            self._busy = False

    def close(self) -> None:
        self._detector.close()
