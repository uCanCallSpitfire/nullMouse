# Null Mouse

**The mouse without the mouse.**

Null Mouse turns an ordinary webcam into a practical, touch-free mouse controller for Windows. There is no physical mouse in the interaction: your hand becomes the pointing device. Move the pointer with your index finger, click without disturbing the pointer finger, and scroll through a hand-relative lock gesture.

It runs entirely on your computer. Camera frames are processed in memory, no account is required, and no camera data is uploaded.

> Status: beta. Null Mouse is usable today, but gesture tuning may still vary with camera quality, lighting, hand angle, and background contrast.

## Why Null Mouse?

In programming, `null` means that no value or object is present. Null Mouse applies that idea literally: mouse control without a physical mouse. Many webcam mouse demos prove that hand tracking is possible, but become frustrating during normal use. Null Mouse is designed around the details that make gesture control usable:

- **Stable pointer movement:** adaptive smoothing reduces jitter without making large movements feel slow.
- **Click without moving the pointer finger:** click uses the thumb and middle finger, leaving the index finger in place.
- **Intentional scroll mode:** index and middle fingers must form a stable joined pose before scroll lock activates.
- **Hand-relative scrolling:** the scroll reference follows the index finger's second joint instead of a fixed camera box.
- **Gesture isolation:** click and scroll cannot fire at the same time, and a cooldown prevents accidental clicks after scrolling.
- **Local by design:** no telemetry, runtime downloads, HTTP client, cloud inference, or frame storage.
- **Recoverable camera loop:** temporary frame loss triggers reconnect attempts instead of immediately closing the application.

## Controls

| Action | Gesture or key |
| --- | --- |
| Move pointer | Move the tip of your index finger |
| Left click | Hold your thumb and middle fingertip together briefly |
| Enter scroll lock | Hold the extended index and middle fingers together |
| Scroll | Move the middle fingertip above or below the lock line |
| Leave scroll lock | Open your hand or lower the middle fingertip below the index finger's second joint |
| Increase sensitivity | Press `+` while the camera window is focused |
| Decrease sensitivity | Press `-` while the camera window is focused |
| Exit | Press `Q`, or press `Esc` twice within one second |

### Scroll lock model

When scroll lock activates, Null Mouse records the middle fingertip's position relative to the index finger's second joint. The colored line shown on the hand is this neutral point.

- Move the middle fingertip above the line to scroll up.
- Move it below the line to scroll down.
- Moving the whole hand does not directly control scrolling because the reference moves with the hand.

## Requirements

- Windows 10 or Windows 11
- Python 3.10 or newer
- A webcam
- Reasonable front lighting

The current release is developed and tested primarily on Windows. The gesture engine is platform-independent, but mouse control and camera behavior have not yet been validated on macOS or Linux.

## Quick Start

```powershell
git clone <repository-url>
cd nullmouse

python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e .

nullmouse
```

You can also run directly from the repository:

```powershell
.\.venv\Scripts\python.exe run.py
```

## Command-Line Options

```text
usage: nullmouse [-h] [--camera CAMERA] [--exposure EXPOSURE] [--model MODEL]
```

| Option | Default | Purpose |
| --- | ---: | --- |
| `--camera` | `0` | Selects the webcam device index |
| `--exposure` | `-5` | Sets manual exposure; lower values are darker but can allow higher FPS |
| `--model` | bundled model | Uses another MediaPipe Hand Landmarker model |

Example:

```powershell
nullmouse --camera 1 --exposure -6 --model C:\models\hand_landmarker.task
```

## Performance and Camera Exposure

Some Windows webcams report 60 FPS but deliver only 15 FPS when automatic exposure chooses a long exposure time. Null Mouse requests MJPG capture and uses manual exposure `-5` by default. On the development camera this increased real capture speed from approximately 15 FPS to approximately 30 FPS at 640x480.

Adjust exposure if needed:

- Use `-6` or `-7` in a bright room for a darker image and potentially steadier frame timing.
- Use `-4` if the hand is too dark to track reliably.
- Improve room lighting before increasing exposure further; high exposure can reduce capture FPS.

Actual performance depends on the webcam, USB connection, lighting, CPU, and driver.

## Configuration

The default behavior lives in [`src/nullmouse/config.py`](src/nullmouse/config.py). It contains separate configuration groups for:

- camera resolution, FPS, exposure, and reconnect behavior;
- MediaPipe inference rate and confidence thresholds;
- pointer sensitivity, smoothing, deadzone, and screen margins;
- click timing, scroll activation, release timing, speed, and gesture thresholds.

Keep gesture changes small and run the unit tests after editing thresholds.

## Privacy and Security

Null Mouse is intentionally offline at runtime:

- Camera frames stay in memory and are not written to disk.
- Hand landmark inference runs locally through MediaPipe.
- The application contains no HTTP client or telemetry integration.
- It does not execute shell commands or download models at runtime.
- Runtime logs contain application state and FPS information, not images or hand coordinates.

The application does control the operating-system pointer and can issue clicks and scroll events. Review the source before running it if you obtained the project from an untrusted mirror.

## Project Structure

```text
nullmouse/
|-- .github/workflows/test.yml   # Windows CI
|-- models/                      # Local MediaPipe model and provenance notes
|-- src/nullmouse/
|   |-- app.py                   # Main lifecycle and keyboard controls
|   |-- camera.py                # Low-latency capture and reconnect logic
|   |-- config.py                # Tunable defaults
|   |-- geometry.py              # Landmark geometry helpers
|   |-- gestures.py              # Exclusive click/scroll state machine
|   |-- mouse.py                 # Pointer mapping and OS input
|   |-- overlay.py               # Skeleton and lock-line rendering
|   `-- tracker.py               # Bounded asynchronous MediaPipe tracking
|-- tests/                       # Gesture and geometry tests
|-- pyproject.toml               # Package metadata and CLI entry point
`-- run.py                       # Direct repository launcher
```

## Architecture

The runtime is deliberately split into narrow components:

1. `Camera` captures mirrored MJPG frames and reconnects after repeated failures.
2. `HandTracker` submits frames to MediaPipe at a bounded inference rate so work cannot accumulate indefinitely.
3. `GestureEngine` converts normalized landmarks into mutually exclusive pointer, click, or scroll decisions.
4. `MouseController` maps the index fingertip into screen space and applies adaptive smoothing.
5. `overlay.draw` renders the hand skeleton, control area, mode, FPS, and joint-relative scroll line.
6. `NullMouseApp` coordinates lifecycle, input, logging, and cleanup.

## Tests

```powershell
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
```

The test suite currently covers:

- geometry calculations;
- open-hand scroll rejection;
- delayed scroll-lock activation;
- joint-relative scroll direction;
- scroll release when the middle finger drops below the index joint;
- stable-hold click activation;
- prevention of repeated click firing while the gesture remains closed.

GitHub Actions runs the tests and compiles the source on Windows for every push and pull request.

## Logs

Runtime logs are written to:

```text
logs/nullmouse.log
```

The directory is ignored by Git. Useful entries include camera settings, startup and shutdown events, reconnect attempts, exceptions, and periodic display FPS measurements.

## Troubleshooting

### The application runs at about 15 FPS

Try a lower manual exposure and improve room lighting:

```powershell
nullmouse --exposure -6
```

Also close applications that may be using the same webcam.

### The image is too dark

Increase lighting first. If necessary, try:

```powershell
nullmouse --exposure -4
```

### The wrong camera opens

Try another device index:

```powershell
nullmouse --camera 1
```

### Pointer movement feels too slow or too sensitive

Focus the camera window and press `+` or `-`. Sensitivity changes the size of the active camera area mapped to the entire screen.

### Accidental clicks occur

- Keep the index finger steady while touching thumb to middle finger.
- Fully separate thumb and middle finger before trying another click.
- Avoid starting the click while index and middle fingers are close enough to become a scroll candidate.

### Scroll lock does not activate

- Keep index and middle fingers extended, parallel, and joined.
- Fold or relax ring and little fingers; a fully open hand intentionally blocks scroll mode.
- Hold the pose briefly instead of tapping it.

### The window closes or the camera disconnects

Check `logs/nullmouse.log`. Camera frame loss should trigger reconnect attempts. A Python exception is recorded with a traceback.

## Known Limitations

- Strong backlighting, motion blur, or fingers leaving the camera frame can reduce tracking quality.
- Similar-looking hand poses can still require practice.
- Only left click and vertical scrolling are implemented.
- Multi-monitor mapping is not yet configurable.
- The bundled model is a third-party MediaPipe asset; see [`models/README.md`](models/README.md).
- macOS and Linux support is not currently verified.

## Roadmap

- Calibration screen and per-user gesture tuning
- Config file and persistent sensitivity
- Pause/resume hotkey
- Multi-monitor selection
- Optional right-click gesture
- Packaged Windows release without a separate Python installation
- Automated camera and long-running stability diagnostics

## Contributing

Bug reports and focused pull requests are welcome. For gesture changes:

1. Describe the hand pose and failure mode clearly.
2. Keep click and scroll decisions mutually exclusive.
3. Add or update a unit test for state-machine behavior.
4. Run the full test suite before opening a pull request.
5. Avoid adding network access or telemetry without an explicit design discussion.

## How to Present the Project

### One-line pitch

> Null Mouse is the mouse without the mouse: local hand tracking for pointer movement, clicking, and scrolling on Windows.

### Short description

> Turn a standard webcam into a touch-free mouse controller. Point with your index finger, click with a thumb-to-middle gesture, and scroll using a joint-relative lock line. Null Mouse runs locally with MediaPipe and does not upload camera frames.

### GitHub repository description

```text
The mouse without the mouse: private, local webcam control for pointing, clicking, and scrolling on Windows.
```

### Suggested GitHub topics

```text
computer-vision  hand-tracking  mediapipe  opencv  pyautogui
gesture-control  virtual-mouse  accessibility  windows  python
```

### Positioning

Lead with **local processing, controlled gestures, and practical usability**. Avoid presenting Null Mouse as a complete mouse replacement or making accessibility claims that have not been validated with users. A good launch demo should show pointer movement, one deliberate click, scroll-lock activation, movement of the joint-relative line, and the privacy section of this README.

## License

The source code is released under the [MIT License](LICENSE). The bundled MediaPipe model is a third-party asset and is subject to its upstream terms.
