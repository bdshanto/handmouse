# Architecture

```
camera -> tracker -> gestures -> controller -> mouse
          (21 points) (HandPose)  (decisions)   (SendInput)
```

| File in `src/handmouse/` | Job |
|---|---|
| `app.py` | tkinter window, settings controls, hotkey |
| `engine.py` | Background thread that runs the pipeline and cleans up. It can start with mouse control off, as a preview |
| `tracker.py` | Camera, MediaPipe and preview drawing. The only file that imports `cv2` and `mediapipe` |
| `gestures.py` | Measures the hand: pinch gaps and hand shapes |
| `controller.py` | Turns poses over time into moves, clicks, scrolling, zoom, swipes and taps |
| `filters.py` | One Euro filter that steadies the cursor |
| `cameras.py` | Lists cameras by name through DirectShow, numbered as OpenCV numbers them |
| `mouse.py` | Windows `SendInput`, shortcuts and the global hotkey |
| `model.py` | Finds, downloads and checks the hand model |
| `settings.py` | Loads and saves settings |

Other files:

| File | Job |
|---|---|
| `tests/hands.py` | Made-up hand points for the tests, so no camera pictures are needed |
| `scripts/draw_gestures.py` | Draws the README pictures in `docs/images` from those hands |
| `scripts/take_screenshot.py` | Takes `docs/images/app.png`: the real window with a made-up hand in the preview |
| `scripts/build_exe.bat` | Builds a one-file exe with PyInstaller, with the hand model packed in |
| `scripts/sign_exe.py` | Signs that exe with `signtool` and a timestamp, if a certificate is set in environment variables; otherwise leaves it unsigned |
| `run.bat` | Creates `.venv` on the first run, then starts the app |

## Gestures

`gestures.py` names one hand shape per frame, and `controller.py` decides what it does:

| Hand | Controller | Mouse call |
|---|---|---|
| Open hand | Move (touchpad: relative with acceleration; else: absolute) | `move` |
| Thumb + index pinch | Click, double-click, drag after 2.5% of movement | `left_down`, `left_up` |
| Thumb + middle pinch | Right-click once | `right_click` |
| Thumb + ring pinch | Middle-click; held and moved up or down, zoom | `middle_click`, `zoom` (Ctrl + wheel) |
| `FIST` | Pause: lift off in touchpad mode | none |
| `TWO` | Scroll, locked to the first direction, with a glide after a flick | `scroll`, `scroll_sideways` |
| `THREE` | Swipe: app switcher, Task View, show desktop; or track and volume with `media_swipes`; tap: Search | `switch_app`, `task_view`, `show_desktop`, `change_track`, `change_volume`, `search` |
| `FOUR` (index and little finger) | Swipe sideways: virtual desktop; tap: Notification center | `switch_desktop`, `notifications` |

`settings.gestures` turns off `THREE`, `FOUR` and the ring pinch; `settings.taps` turns off taps only.

## Rules to keep

- **Never leave a button or key held down.** The app switcher keeps Alt down while it is open. `HandController.release()` runs when control is turned off, the hand is lost for 0.3 s, the engine stops, or an error occurs.
- **The cursor follows the knuckles, not a fingertip.** Fingertips move when you pinch, which would pull the click off its target.
- **The cursor stays still during a click.** A held pinch becomes a drag only after the hand moves 2.5% of the screen.
- **A hand shape must last 3 frames** to start or end, so one bad frame cannot trigger or drop a gesture. Pinches win over three fingers.
- **A hand shape is harder to leave than to enter.** `read_pose` gets the last frame's shape, and each finger must go a little past its limit to end it, so a finger resting near a limit, such as a relaxed little finger, cannot flip the shape every frame.
- **A tap goes from an open hand back to an open hand**, quickly and without moving. A fist that opens passes through three fingers up, so it must not count.
- **Gestures are measured against hand size**, so they work near and far from the camera.
- **Only the window thread touches tkinter.** The engine leaves its status and preview for the window to collect.
- `gestures.py` and `controller.py` use no camera or Windows code, so they can be tested anywhere.
