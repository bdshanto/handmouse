# Contributing to HandMouse

Thanks for helping! Bug reports, features, docs and tests are all welcome.

## Getting started

1. Fork the repository and clone your fork.
2. Set up and start the app:
   ```bat
   python -m venv .venv
   .venv\Scripts\activate
   pip install -e .[dev]
   python -m handmouse
   ```

App code lives in `src/handmouse/` and tests in `tests/`. [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) explains the parts and the rules they rely on.

## Workflow

1. Open an issue that describes the change, and assign it.
2. Branch from it: `git checkout -b feat/<issue#>-short-name` (or `fix/`, `docs/`, `chore/`, `test/`).
3. Make a focused change and add a test. A bug fix needs a test that fails without the fix.
4. Before you commit, all of these must pass:
   ```bat
   ruff format --check .
   ruff check .
   pytest
   ```
5. Use [Conventional Commits](https://www.conventionalcommits.org/): `feat:`, `fix:`, `docs:`, `chore:`, `test:`. Commit under your own name, with no `Co-Authored-By` lines.
6. Open a pull request into `main` that links the issue (`Closes #N`). Never push straight to `main`.
7. Delete the branch after the merge.

If you change gestures or mouse behaviour, also try it with a real camera: move, click, double-click, drag, right-click, scroll, zoom, swipes, fist and Ctrl+Alt+H.

CI runs on pull requests into `main` only. Add user-visible changes to `CHANGELOG.md`; the maintainer sets the version in `src/handmouse/__init__.py`.

## Never commit

- Secrets: keys, tokens, passwords, `.env` files, signing certificates. Check `git diff --cached --name-only` before each commit.
- Camera pictures or video of people. Tests use made-up hand points.
- The hand model, builds or `.venv`.

## Conduct and license

By taking part you agree to the [Code of Conduct](CODE_OF_CONDUCT.md), and that your contributions are under the [MIT License](LICENSE).
