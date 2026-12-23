"""Signs the built exe with a code-signing certificate, if one is set. Used by build_exe.bat.

The certificate comes only from environment variables, so nothing secret is ever committed:

- HANDMOUSE_SIGN_THUMBPRINT: a certificate in your Windows certificate store, including one
  on a USB token. Preferred, because no password is needed here.
- HANDMOUSE_SIGN_PFX and HANDMOUSE_SIGN_PASSWORD: a .pfx file and its password.
- HANDMOUSE_SIGN_TIMESTAMP (optional): the timestamp server. The timestamp keeps the
  signature valid after the certificate expires.
- HANDMOUSE_SIGNTOOL (optional): the path to signtool.exe, if it is not found by itself.

With none of the certificate variables set, the exe is left unsigned and the build carries on.

    python scripts/sign_exe.py dist\\HandMouse-<version>.exe
"""

from __future__ import annotations

import glob
import os
import shutil
import subprocess
import sys
from collections.abc import Mapping

TIMESTAMP = "http://timestamp.digicert.com"
KITS = r"C:\Program Files (x86)\Windows Kits\10\bin"


def find_signtool(env: Mapping[str, str]) -> str | None:
    """signtool.exe: from HANDMOUSE_SIGNTOOL, the PATH, or the newest Windows SDK."""
    if env.get("HANDMOUSE_SIGNTOOL"):
        return env["HANDMOUSE_SIGNTOOL"]
    if found := shutil.which("signtool"):
        return found
    kits = glob.glob(os.path.join(KITS, "*", "x64", "signtool.exe"))
    return max(kits, key=_sdk_version) if kits else None


def _sdk_version(path: str) -> tuple[int, ...]:
    folder = os.path.basename(os.path.dirname(os.path.dirname(path)))
    return tuple(int(part) for part in folder.split(".") if part.isdigit())


def sign_command(signtool: str, exe: str, env: Mapping[str, str]) -> list[str] | None:
    """The signtool command to sign ``exe``, or None when no certificate is set."""
    thumbprint = env.get("HANDMOUSE_SIGN_THUMBPRINT", "").replace(" ", "")
    pfx = env.get("HANDMOUSE_SIGN_PFX", "")
    if thumbprint:
        certificate = ["/sha1", thumbprint]
    elif pfx:
        certificate = ["/f", pfx]
        if env.get("HANDMOUSE_SIGN_PASSWORD"):
            certificate += ["/p", env["HANDMOUSE_SIGN_PASSWORD"]]
    else:
        return None
    timestamp = env.get("HANDMOUSE_SIGN_TIMESTAMP") or TIMESTAMP
    return [
        signtool,
        "sign",
        *certificate,
        "/fd",
        "SHA256",
        "/tr",
        timestamp,
        "/td",
        "SHA256",
        "/d",
        "HandMouse",
        exe,
    ]


def main(argv: list[str], env: Mapping[str, str]) -> int:
    if len(argv) != 1:
        print("usage: python scripts/sign_exe.py <exe>")
        return 2
    exe = argv[0]
    if not os.path.isfile(exe):
        print(f"Cannot sign {exe}: the file does not exist.")
        return 1
    command = sign_command("signtool", exe, env)
    if command is None:
        print("Not signed: no certificate set (see scripts/sign_exe.py).")
        return 0
    signtool = find_signtool(env)
    if signtool is None:
        print("Cannot sign: signtool.exe was not found. Install the Windows SDK.")
        return 1
    command[0] = signtool
    if subprocess.run(command).returncode != 0:  # signtool prints why
        print("Signing failed.")
        return 1
    # /pa: check with the rules Windows uses for apps, including the timestamp.
    if subprocess.run([signtool, "verify", "/pa", exe]).returncode != 0:
        print("The signature does not check out.")
        return 1
    print(f"Signed {exe}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:], os.environ))
