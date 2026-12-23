# Security Policy

## Supported versions
Only the latest release on `main` receives security fixes.

## Reporting a vulnerability
Please **do not** open a public issue. Use GitHub's
[private vulnerability reporting](https://github.com/bdshanto/handmouse/security/advisories/new) (Security tab → "Report a vulnerability").

Include steps to reproduce, impact, and affected versions.

## What HandMouse does with your data
- Camera pictures are processed in memory on your computer. They are never saved or sent anywhere.
- The only network request is the one-time download of Google's MediaPipe hand model from huggingface.co, after you agree to it. The download is saved under a temporary name and used only if it is a valid model file. The exe built by `scripts\build_exe.bat` contains the model and makes no network requests.
- Settings are stored as plain JSON in `%LOCALAPPDATA%\HandMouse`.
- HandMouse sends mouse and keyboard input through the Windows `SendInput` API. It releases every button and key when control stops, and it cannot send input to apps that run as administrator unless it runs as administrator too.

## Secrets
HandMouse needs no keys or accounts. If you find a committed secret, report it privately so it can be revoked and removed from history.
