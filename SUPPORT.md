# Getting Help

- **Questions and ideas:** open an [issue](https://github.com/bdshanto/handmouse/issues). Use the feature request template for new gestures or settings.
- **Bugs:** use the bug report template. Say which gesture went wrong, your camera, your Windows version, and whether you ran `run.bat` or the exe.
- **Security problems:** see [SECURITY.md](SECURITY.md); do not post them publicly.

Never attach camera pictures or video of people to an issue.

## Common problems

| Problem | Try this |
|---|---|
| The preview shows the wrong camera, or none | Pick another one under **Camera**: it shows a preview without moving the mouse. Plugged one in? Press **Find cameras** |
| A camera is missing from the list | Check Windows Settings > Privacy & security > Camera, and close other apps that use it |
| Clicks are missed | Raise **Pinch sensitivity**. Keep the other fingers open while pinching |
| Clicks happen by accident | Lower **Pinch sensitivity** |
| The cursor shakes | Raise **Smoothing**, and use even light with your palm facing the camera |
| The cursor lags | Lower **Smoothing** |
| Search, swipes or zoom start by accident | Turn off **Quick taps** or **Swipes, zoom and middle-click** |
| Scrolling goes the wrong way | Change **Page follows my hand when scrolling** |
| Nothing happens in one app | That app probably runs as administrator. Windows blocks input to it unless HandMouse also runs as administrator |
| The mouse is out of control | Press **Ctrl+Alt+H** to turn mouse control off |
| The hand model will not download | Check your internet connection; it comes from huggingface.co. The exe from `scripts\build_exe.bat` already contains it |

See the gestures and settings in the [README](README.md).
