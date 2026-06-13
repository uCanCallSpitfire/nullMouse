from __future__ import annotations

import argparse
import logging
from dataclasses import replace
from pathlib import Path

from .app import NullMouseApp
from .config import AppConfig


def main() -> None:
    parser = argparse.ArgumentParser(description="Control the mouse with one hand and a webcam.")
    parser.add_argument("--camera", type=int, default=0, help="Camera device index")
    parser.add_argument("--exposure", type=float, default=-5.0, help="Manual camera exposure; lower is darker and faster")
    parser.add_argument("--model", type=Path, help="Path to a MediaPipe hand landmarker model")
    args = parser.parse_args()

    config = AppConfig()
    tracking = config.tracking if args.model is None else replace(config.tracking, model_path=args.model)
    camera = replace(config.camera, device=args.camera, exposure=args.exposure)
    config = replace(config, camera=camera, tracking=tracking)
    app = NullMouseApp(config)
    try:
        app.run()
    except KeyboardInterrupt:
        logging.info("Interrupted from terminal")
    except Exception:
        logging.exception("Fatal application error")
        raise
