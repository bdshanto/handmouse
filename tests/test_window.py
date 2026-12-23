"""Opens the real window. Skipped where tkinter or a screen is missing."""

import pytest

tk = pytest.importorskip("tkinter")


def test_window_opens_and_closes(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    from handmouse.app import App

    try:
        root = tk.Tk()
    except tk.TclError as error:
        pytest.skip(str(error))
    app = App(root)
    root.update()
    app.close()
    assert (tmp_path / "HandMouse" / "settings.json").exists()


def test_preview_picture_is_readable_by_tk():
    np = pytest.importorskip("numpy")
    from handmouse.tracker import draw_preview

    try:
        root = tk.Tk()
    except tk.TclError as error:
        pytest.skip(str(error))
    data = draw_preview(np.zeros((480, 640, 3), np.uint8), None, 1.6, True)
    photo = tk.PhotoImage(master=root, data=data)
    assert (photo.width(), photo.height()) == (480, 360)
    root.destroy()


def test_choosing_a_camera_saves_it(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    from handmouse import app as window

    monkeypatch.setattr(window, "camera_names", lambda: ["Built-in", "USB"])
    try:
        root = tk.Tk()
    except tk.TclError as error:
        pytest.skip(str(error))
    app = window.App(root)
    assert list(app.camera_box["values"]) == ["0: Built-in", "1: USB"]
    app.camera_box.current(1)
    app._choose_camera()
    assert app.settings.camera_index == 1 and app.engine is None
    app.close()
