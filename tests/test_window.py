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


def test_choosing_a_camera_previews_it_without_moving_the_mouse(tmp_path, monkeypatch):
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path))
    from engine_fakes import FRAME, Device
    from test_controller import FakeMouse
    from test_engine import wait_for

    from handmouse import app as window

    mouse, opened = FakeMouse(), []

    def open_devices(index, report):
        opened.append(index)
        return Device(FRAME), Device()

    monkeypatch.setattr(window, "camera_names", lambda: ["Built-in", "USB"])
    monkeypatch.setattr(window, "find_model", lambda: tmp_path)
    monkeypatch.setattr(window, "WindowsMouse", lambda: mouse)
    monkeypatch.setattr(window, "open_devices", open_devices)
    monkeypatch.setattr(window, "draw", lambda *args: None)
    try:
        root = tk.Tk()
    except tk.TclError as error:
        pytest.skip(str(error))
    app = window.App(root)
    assert list(app.camera_box["values"]) == ["0: Built-in", "1: USB"]
    try:
        app.camera_box.current(1)
        app._choose_camera()
        assert app.settings.camera_index == 1
        assert app.engine is not None and not app.engine.control.is_set()
        assert app.control_button["text"] == "Turn mouse control on"

        app.toggle_control()  # it is the right camera: use it
        app.camera_box.current(0)
        app._choose_camera()  # switching while on keeps control on
        assert app.engine.control.is_set()
        wait_for(lambda: ("down",) in mouse.events)  # the pinching fake hand now clicks
        assert opened == [1, 0]
    finally:
        app.close()
