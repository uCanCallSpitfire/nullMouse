from __future__ import annotations

import logging
import time
from logging.handlers import RotatingFileHandler

import cv2

from .camera import Camera
from .config import AppConfig
from .gestures import GestureEngine, Mode
from .mouse import MouseController
from .overlay import draw
from .tracker import HandTracker


class NullMouseApp:
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self._configure_logging()

    def run(self) -> None:
        camera = Camera(self.config.camera)
        tracker = HandTracker(self.config.tracking)
        gestures = GestureEngine(self.config.gestures)
        mouse = MouseController(self.config.pointer)
        window = self.config.window_name
        cv2.namedWindow(window, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(window, 960, 720)
        cv2.moveWindow(window, 80, 80)

        frame_count = 0
        fps = 0.0
        fps_started_at = time.monotonic()
        last_fps_log_at = fps_started_at
        last_escape_at = 0.0
        logging.info("Application started")

        try:
            while True:
                frame = camera.read()
                if frame is None:
                    cv2.waitKey(1)
                    continue

                frame = cv2.flip(frame, 1)
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                tracker.submit(rgb)
                points = tracker.latest()
                now = time.monotonic()
                result = gestures.update(points, now)

                if points is not None:
                    if result.mode is Mode.SCROLL:
                        mouse.scroll(result.scroll_amount)
                    else:
                        mouse.move(points[8])
                        if result.click:
                            mouse.click()

                frame_count += 1
                elapsed = now - fps_started_at
                if elapsed >= 0.5:
                    fps = frame_count / elapsed
                    frame_count = 0
                    fps_started_at = now
                if now - last_fps_log_at >= 5.0:
                    logging.info("Display FPS: %.1f", fps)
                    last_fps_log_at = now

                draw(frame, points, result, mouse.control_area(), fps, mouse.sensitivity)
                cv2.imshow(window, frame)
                if cv2.getWindowProperty(window, cv2.WND_PROP_VISIBLE) < 1:
                    logging.info("Window closed")
                    break

                key = cv2.waitKey(1) & 0xFF
                if key == ord("q"):
                    logging.info("Quit key pressed")
                    break
                if key == 27:
                    if now - last_escape_at < 1.0:
                        logging.info("Double Escape pressed")
                        break
                    last_escape_at = now
                elif key in (ord("+"), ord("=")):
                    mouse.adjust_sensitivity(1)
                elif key in (ord("-"), ord("_")):
                    mouse.adjust_sensitivity(-1)
        finally:
            tracker.close()
            camera.close()
            cv2.destroyAllWindows()
            logging.info("Application stopped")

    def _configure_logging(self) -> None:
        self.config.log_path.parent.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(
            self.config.log_path,
            maxBytes=500_000,
            backupCount=2,
            encoding="utf-8",
        )
        handler.setFormatter(logging.Formatter("%(asctime)s | %(levelname)s | %(message)s"))
        root = logging.getLogger()
        root.setLevel(logging.INFO)
        root.handlers.clear()
        root.addHandler(handler)
