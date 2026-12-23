"""scripts/sign_exe.py: the signtool command, without signing anything."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import sign_exe  # noqa: E402


def test_no_certificate_means_no_signing():
    assert sign_exe.sign_command("signtool", "app.exe", {}) is None


def test_no_certificate_leaves_the_build_going(tmp_path, capsys):
    exe = tmp_path / "app.exe"
    exe.write_bytes(b"MZ")
    assert sign_exe.main([str(exe)], {}) == 0
    assert "Not signed" in capsys.readouterr().out


def test_a_store_certificate_is_used_by_thumbprint():
    command = sign_exe.sign_command("signtool", "app.exe", {"HANDMOUSE_SIGN_THUMBPRINT": "ab cd"})
    assert command[:4] == ["signtool", "sign", "/sha1", "abcd"]
    assert command[-1] == "app.exe"


def test_a_pfx_file_and_password():
    env = {"HANDMOUSE_SIGN_PFX": "key.pfx", "HANDMOUSE_SIGN_PASSWORD": "secret"}
    command = sign_exe.sign_command("signtool", "app.exe", env)
    assert command[2:6] == ["/f", "key.pfx", "/p", "secret"]


def test_signatures_use_sha256_and_a_timestamp():
    command = sign_exe.sign_command("signtool", "app.exe", {"HANDMOUSE_SIGN_PFX": "key.pfx"})
    assert "/p" not in command
    assert command[command.index("/fd") + 1] == "SHA256"
    assert command[command.index("/tr") + 1] == sign_exe.TIMESTAMP
    env = {"HANDMOUSE_SIGN_PFX": "key.pfx", "HANDMOUSE_SIGN_TIMESTAMP": "http://ts.example"}
    command = sign_exe.sign_command("signtool", "app.exe", env)
    assert command[command.index("/tr") + 1] == "http://ts.example"


def test_a_missing_exe_fails(tmp_path):
    assert sign_exe.main([str(tmp_path / "missing.exe")], {"HANDMOUSE_SIGN_PFX": "k"}) == 1


def test_the_newest_sdk_signtool_wins(tmp_path, monkeypatch):
    for version in ("10.0.22621.0", "10.0.26100.0", "10.0.9200.0"):
        tool = tmp_path / version / "x64" / "signtool.exe"
        tool.parent.mkdir(parents=True)
        tool.write_bytes(b"")
    monkeypatch.setattr(sign_exe, "KITS", str(tmp_path))
    monkeypatch.setattr(sign_exe.shutil, "which", lambda name: None)
    assert "10.0.26100.0" in sign_exe.find_signtool({})
    assert sign_exe.find_signtool({"HANDMOUSE_SIGNTOOL": "C:/tool.exe"}) == "C:/tool.exe"
