# HandMouse

Use your hand as a mouse. HandMouse is a Windows desktop app that watches your hand through a webcam and moves the cursor, clicks, drags and scrolls for you.

## Gestures

| Do this | Mouse action |
|---|---|
| Move your open hand | Move the cursor |
| Make a fist | Lift off: the cursor stays while you reposition your hand |
| Pinch thumb and index finger | Left click (pinch twice for a double-click) |
| Hold that pinch and move | Drag |
| Pinch thumb and middle finger | Right click |
| Pinch thumb and ring finger | Middle click |
| Hold that pinch, move up or down | Zoom in (up) or out (down), with Ctrl + wheel |
| Raise index and middle fingers, move | Scroll up, down, left or right. Flick to keep scrolling |
| Raise three fingers, swipe left or right | Switch apps. Keep moving to go further, relax your hand to choose |
| Raise three fingers, swipe up | Task View |
| Raise three fingers, swipe down | Show the desktop |
| Raise three fingers, then open your hand quickly | Search (like a three-finger tap) |
| Raise only index and little fingers, swipe left or right | Next or previous virtual desktop |
| Raise only index and little fingers, then open your hand quickly | Notification center (like a four-finger tap) |
| Press **Ctrl+Alt+H** | Turn mouse control on or off |

Tips: face your palm to the camera and use even light. When pinching, keep the other fingers open. When raising fingers, fold the others fully.

## Run it

You need Windows 10 or 11, a webcam and 64-bit [Python](https://www.python.org) 3.10 to 3.14.

```bat
git clone https://github.com/bdshanto/handmouse.git
cd handmouse
run.bat
```

The first run installs the packages into `.venv`. The first time you press **Start**, the app asks before downloading Google's hand model (about 8 MB).

To build a standalone `dist\HandMouse-<version>.exe`, run `scripts\build_exe.bat`.

## Settings

- **Camera number**: try 1 or 2 if 0 is the wrong camera.
- **Speed**: how far the cursor goes for the same hand movement.
- **Smoothing**: higher is steadier, lower reacts faster.
- **Pinch sensitivity**: raise it if clicks are missed, lower it if clicks happen by accident.
- **Scroll speed**
- **Touchpad mode**: on, the cursor moves by how far your hand moves, and faster movements go further. Off, your hand's position in the preview box maps straight to the screen.
- **Page follows my hand when scrolling**: reverses the scroll direction.
- **Swipes, zoom and middle-click**: turn these off if they start by accident.
- **Quick taps**: the three-finger and four-finger taps above. A tap starts and ends with an open hand, so opening a fist never counts.
- **Three-finger swipes change track and volume**: like the Windows touchpad option "Change audio and volume". Swipe left or right for the previous or next track, and move up or down to change the volume for as long as you keep moving. Off by default: three-finger swipes switch apps.

Settings and the downloaded model are kept in `%LOCALAPPDATA%\HandMouse`.

## Privacy

HandMouse processes camera pictures in memory on your computer. It does not save or upload them.

## Limits

- It follows one hand and controls the primary screen only.
- Windows blocks it from clicking in apps that run as administrator, unless HandMouse also runs as administrator.
- Keep a normal mouse nearby. Don't rely on HandMouse where a wrong click could do harm.

## How it works

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Contributing

Contributions are welcome. Start with [CONTRIBUTING.md](CONTRIBUTING.md) and the [Code of Conduct](CODE_OF_CONDUCT.md). For help, see [SUPPORT.md](SUPPORT.md); for security problems, see [SECURITY.md](SECURITY.md).

## License

[MIT](LICENSE). Hand tracking uses [MediaPipe](https://github.com/google-ai-edge/mediapipe) (Apache 2.0) and [OpenCV](https://opencv.org) (Apache 2.0).
