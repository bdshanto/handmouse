# Architecture

```
camera -> tracker -> gestures -> controller -> mouse
          (21 points) (HandPose)  (decisions)   (SendInput)
```

| File in `src/handmouse/` | Job |
|---|---|
| `app.py` | tkinter window, settings controls, hotkey |
| `engine.py` | Background thread that runs the pipeline and cleans up |
| `tracker.py` | Camera, MediaPipe and preview drawing. The only file that imports `cv2` and `mediapipe` |
| `gestures.py` | Measures the hand: pinch gaps and hand shapes |
| `controller.py` | Turns poses over time into moves, clicks, scrolling, zoom, swipes and taps |
| `filters.py` | One Euro filter that steadies the cursor |
| `mouse.py` | Windows `SendInput`, shortcuts and the global hotkey |
| `model.py` | Finds, downloads and checks the hand model |
| `settings.py` | Loads and saves settings |

## Rules to keep

- **Never leave a button or key held down.** The app switcher keeps Alt down while it is open. `HandController.release()` runs when control is turned off, the hand is lost for 0.3 s, the engine stops, or an error occurs.
- **The cursor follows the knuckles, not a fingertip.** Fingertips move when you pinch, which would pull the click off its target.
- **The cursor stays still during a click.** A held pinch becomes a drag only after the hand moves 2.5% of the screen.
- **A hand shape must last 3 frames** to start or end, so one bad frame cannot trigger or drop a gesture. Pinches win over three fingers.
- **A tap goes from an open hand back to an open hand**, quickly and without moving. A fist that opens passes through three fingers up, so it must not count.
- **Gestures are measured against hand size**, so they work near and far from the camera.
- **Only the window thread touches tkinter.** The engine leaves its status and preview for the window to collect.
- `gestures.py` and `controller.py` use no camera or Windows code, so they can be tested anywhere.
