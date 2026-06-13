from __future__ import annotations

import logging
import platform
import time

import cv2
import numpy as np

from .config import CameraConfig


class Camera:
    def __init__(self, config: CameraConfig) -> None:
        self.config = config
        self._capture: cv2.VideoCapture | None = None
        self._failures = 0
        self._open()

    def _open(self) -> None:
        backend = cv2.CAP_DSHOW if platform.system() == "Windows" else cv2.CAP_ANY
        capture = cv2.VideoCapture(self.config.device, backend)
        capture.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"MJPG"))
        capture.set(cv2.CAP_PROP_FRAME_WIDTH, self.config.width)
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, self.config.height)
        capture.set(cv2.CAP_PROP_FPS, self.config.fps)
        capture.set(cv2.CAP_PROP_AUTO_EXPOSURE, 0.25)
        capture.set(cv2.CAP_PROP_EXPOSURE, self.config.exposure)
        capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        if not capture.isOpened():
            capture.release()
            raise RuntimeError(f"Could not open camera {self.config.device}")

        self._capture = capture
        self._failures = 0
        logging.info(
            "Camera opened: %.0fx%.0f @ %.0f FPS, exposure %.1f",
            capture.get(cv2.CAP_PROP_FRAME_WIDTH),
            capture.get(cv2.CAP_PROP_FRAME_HEIGHT),
            capture.get(cv2.CAP_PROP_FPS),
            capture.get(cv2.CAP_PROP_EXPOSURE),
        )

    def read(self) -> np.ndarray | None:
        if self._capture is None:
            try:
                self._open()
            except RuntimeError:
                logging.exception("Camera is unavailable; retrying")
                time.sleep(0.25)
                return None
        assert self._capture is not None
        ok, frame = self._capture.read()
        if ok:
            self._failures = 0
            return frame

        self._failures += 1
        if self._failures >= self.config.reconnect_after_failures:
            logging.warning("Camera stopped delivering frames; reconnecting")
            self._capture.release()
            self._capture = None
            time.sleep(0.20)
            try:
                self._open()
            except RuntimeError:
                logging.exception("Camera reconnect failed")
        return None

    def close(self) -> None:
        if self._capture is not None:
            self._capture.release()
            self._capture = None
