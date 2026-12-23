# HandMouse

Use your hand as a mouse. HandMouse is a Windows desktop app that watches your hand through a webcam and gives you the gestures of a modern laptop touchpad: move, click, drag, scroll, zoom, swipe and tap.

**[Download HandMouse for Windows](https://github.com/bdshanto/handmouse/releases/latest)**: one exe, no install or Python needed. See [Get it](#get-it).

<p align="center">
<img src="docs/images/move.svg" width="110" alt="Open hand moves the cursor">
<img src="docs/images/left-click.svg" width="110" alt="Pinch thumb and index to click">
<img src="docs/images/scroll.svg" width="110" alt="Two fingers scroll">
<img src="docs/images/three-swipe.svg" width="110" alt="Three-finger swipe">
<img src="docs/images/three-tap.svg" width="110" alt="Three-finger tap">
</p>

<p align="center">
<img src="docs/images/app.png" width="560" alt="The HandMouse window: camera preview with the tracked hand, camera list, settings and gesture help">
</p>

## Features

- **Pointer**: move, click, double-click, drag, right-click and middle-click.
- **Touchpad mode**: the cursor moves by how far your hand moves, with acceleration, and a fist lifts off so you can reposition your hand. You can also switch to direct mode, where your hand's position maps straight to the screen.
- **Scrolling**: up, down, left and right, with inertia after a flick and an option for natural (reversed) scrolling.
- **Zoom in and out**: Ctrl + wheel, which works in browsers, Office, Explorer and most apps.
- **Windows 11 touchpad gestures**: three-finger swipes to switch apps, open Task View or show the desktop; four-finger swipes to switch virtual desktops; a three-finger tap for Search and a four-finger tap for the Notification center.
- **Track and volume swipes** (optional): like Windows' "Change audio and volume" touchpad setting.
- **Steady**: a One Euro filter smooths the cursor, the cursor holds still while you click, and every gesture is measured against your hand's size, so it works near and far from the camera.
- **Safe**: no button or key is ever left held down, and **Ctrl+Alt+H** turns mouse control on or off from any app.
- **Any camera**: choose between built-in, USB and virtual cameras by name, preview each one before it moves the mouse, and switch while running.
- **Private**: camera pictures stay in memory on your computer.

## Gestures

The pictures show a right hand, palm to the camera, as it looks in the preview. Blue marks the fingertips that matter, and orange shows how to move.

| | Do this | Action |
|---|---|---|
| <img src="docs/images/move.svg" width="110" alt="Open hand"> | Move your open hand | Move the cursor |
| <img src="docs/images/fist.svg" width="110" alt="Fist"> | Make a fist | Lift off: the cursor stays while you reposition your hand |
| <img src="docs/images/left-click.svg" width="110" alt="Thumb and index pinch"> | Pinch thumb and index finger | Left click. Pinch twice for a double-click |
| <img src="docs/images/drag.svg" width="110" alt="Held pinch, moving"> | Hold that pinch and move | Drag |
| <img src="docs/images/right-click.svg" width="110" alt="Thumb and middle pinch"> | Pinch thumb and middle finger | Right click |
| <img src="docs/images/zoom.svg" width="110" alt="Thumb and ring pinch"> | Pinch thumb and ring finger. Hold it and move up or down | Middle click. Held: zoom in (up) or out (down) |
| <img src="docs/images/scroll.svg" width="110" alt="Index and middle up"> | Raise index and middle fingers and move | Scroll up, down, left or right. Flick to keep scrolling |
| <img src="docs/images/three-swipe.svg" width="110" alt="Three fingers up"> | Raise three fingers and swipe | Left or right: switch apps (keep moving to go further, relax your hand to choose). Up: Task View. Down: show the desktop |
| <img src="docs/images/three-tap.svg" width="110" alt="Three fingers, tap"> | Raise three fingers, then open your hand quickly | Search, like a three-finger tap |
| <img src="docs/images/four-swipe.svg" width="110" alt="Index and little finger up"> | Raise only index and little fingers and swipe left or right | Next or previous virtual desktop (Windows' four-finger swipe) |
| <img src="docs/images/four-tap.svg" width="110" alt="Index and little finger, tap"> | Raise only index and little fingers, then open your hand quickly | Notification center, like a four-finger tap |
| | Press **Ctrl+Alt+H** | Turn mouse control on or off |

With **Three-finger swipes change track and volume** on, three-finger swipes instead go to the previous or next track (left or right) and change the volume (up or down, for as long as you keep moving).

A tap starts and ends with an open hand and takes under about half a second without moving, so opening a fist never counts as one.

Tips: face your palm to the camera and use even light. When pinching, keep the other fingers open. When raising fingers, fold the others fully.

## Get it

You need Windows 10 or 11 (64-bit) and a webcam.

### Download the app (easiest)

1. Open the [latest release](https://github.com/bdshanto/handmouse/releases/latest) and download `HandMouse-<version>.exe`.
2. Double-click it. There is nothing to install, and the hand model is built in, so it works offline.

The exe is not code-signed yet, so Windows SmartScreen may say it is unrecognised. Choose **More info**, then **Run anyway**. To check the download, compare `certutil -hashfile HandMouse-<version>.exe SHA256` with the `.sha256` file on the release page.

### Run from source

You also need 64-bit [Python](https://www.python.org) 3.10 to 3.14.

```bat
git clone https://github.com/bdshanto/handmouse.git
cd handmouse
run.bat
```

The first run installs the packages into `.venv`. The first time you press **Start**, the app asks before downloading Google's hand model (about 8 MB).

To build the standalone `dist\HandMouse-<version>.exe` yourself, run `scripts\build_exe.bat`. If a code-signing certificate is set, the build also signs the exe; see [scripts/sign_exe.py](scripts/sign_exe.py).

## Settings

- **Camera**: pick a camera by name, such as a built-in webcam, a USB webcam or a virtual camera. Choosing one while the camera is off shows a preview with mouse control off, so you can check it is the right camera; then press **Turn mouse control on**. Choosing one while the camera is on switches to it straight away. Press **Find cameras** after plugging one in.
- **Speed**: how far the cursor goes for the same hand movement.
- **Smoothing**: higher is steadier, lower reacts faster.
- **Pinch sensitivity**: raise it if clicks are missed, lower it if clicks happen by accident.
- **Scroll speed**
- **Touchpad mode**: on, the cursor moves by how far your hand moves, and faster movements go further. Off, your hand's position in the preview box maps straight to the screen.
- **Page follows my hand when scrolling**: reverses the scroll direction.
- **Swipes, zoom and middle-click**: turn these off if they start by accident. This also turns off the taps.
- **Quick taps: Search and Notification center**: the three-finger and four-finger taps above.
- **Three-finger swipes change track and volume**: off by default, so three-finger swipes switch apps.
- **Keep this window on top**: keeps the preview visible over other windows.

Settings and the downloaded model are kept in `%LOCALAPPDATA%\HandMouse`.

## Privacy

HandMouse processes camera pictures in memory on your computer. It does not save or upload them.

## Limits

- It follows one hand and controls the primary screen only.
- Windows blocks it from clicking in apps that run as administrator, unless HandMouse also runs as administrator.
- Keep a normal mouse nearby. Don't rely on HandMouse where a wrong click could do harm.

## How it works

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). The gesture pictures are drawn from the made-up hands the tests use; redraw them with `python scripts/draw_gestures.py`. The screenshot is the real window showing one of those hands instead of a camera picture; retake it with `python scripts/take_screenshot.py`.

## Contributing

Contributions are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md). For help, see [SUPPORT.md](SUPPORT.md); for security problems, see [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE). Hand tracking uses [MediaPipe](https://github.com/google-ai-edge/mediapipe) (Apache 2.0) and [OpenCV](https://opencv.org) (Apache 2.0).
