from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True, slots=True)
class CameraConfig:
    device: int = 0
    width: int = 640
    height: int = 480
    fps: int = 60
    exposure: float = -5.0
    reconnect_after_failures: int = 12


@dataclass(frozen=True, slots=True)
class TrackingConfig:
    model_path: Path = PROJECT_ROOT / "models" / "hand_landmarker.task"
    inference_fps: int = 30
    stale_after_seconds: float = 0.30
    detection_confidence: float = 0.50
    presence_confidence: float = 0.50
    tracking_confidence: float = 0.50


@dataclass(frozen=True, slots=True)
class PointerConfig:
    sensitivity: float = 2.35
    minimum_sensitivity: float = 0.8
    maximum_sensitivity: float = 4.0
    sensitivity_step: float = 0.2
    slow_alpha: float = 0.24
    fast_alpha: float = 0.70
    fast_distance: float = 150.0
    deadzone: float = 6.0
    screen_margin: int = 12


@dataclass(frozen=True, slots=True)
class GestureConfig:
    scroll_activate_seconds: float = 0.14
    scroll_release_seconds: float = 0.25
    scroll_interval_seconds: float = 0.025
    scroll_join_ratio: float = 0.64
    scroll_join_exit_ratio: float = 1.02
    scroll_parallel_cosine: float = 0.60
    scroll_deadzone_ratio: float = 0.035
    scroll_speed: float = 105.0
    scroll_max_step: int = 65
    middle_below_joint_tolerance: float = 0.04
    click_close_ratio: float = 0.34
    click_release_ratio: float = 0.52
    click_hold_seconds: float = 0.11
    click_cooldown_seconds: float = 0.28
    click_after_scroll_delay: float = 0.28


@dataclass(frozen=True, slots=True)
class AppConfig:
    camera: CameraConfig = field(default_factory=CameraConfig)
    tracking: TrackingConfig = field(default_factory=TrackingConfig)
    pointer: PointerConfig = field(default_factory=PointerConfig)
    gestures: GestureConfig = field(default_factory=GestureConfig)
    log_path: Path = PROJECT_ROOT / "logs" / "nullmouse.log"
    window_name: str = "Null Mouse"
