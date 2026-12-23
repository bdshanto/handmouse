# HandMouse

Use your hand as a mouse. HandMouse is a Windows desktop app that watches your hand through a webcam and moves the cursor, clicks, drags and scrolls for you.

## Gestures

| Do this | Mouse action |
|---|---|
| Move your open hand | Move the cursor |
| Pinch thumb and index finger | Left click (pinch twice for a double-click) |
| Hold that pinch and move | Drag |
| Pinch thumb and middle finger | Right click |
| Raise only index and middle fingers, move up or down | Scroll |
| Make a fist | Pause the cursor |
| Press **Ctrl+Alt+H** | Turn mouse control on or off |

Tips: face your palm to the camera, keep the fingers you aren't pinching open, and use even light. The box in the preview is the area that maps to the whole screen.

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
