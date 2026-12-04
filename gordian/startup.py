"""Launch Gordian Knot when Windows signs in.

A shortcut in the user Startup folder runs the same batch file as the Start
menu entry. The Settings menu reads and writes that shortcut.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from gordian.app_icon import ensure_application_icon
from gordian.paths import log_exception, project_root


def startup_shortcut() -> Path:
    appdata = os.environ.get("APPDATA")
    base = Path(appdata) if appdata else Path.home() / "AppData" / "Roaming"
    return base / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / "Gordian Knot.lnk"


def is_launch_on_startup() -> bool:
    if os.name != "nt":
        return False
    try:
        return startup_shortcut().is_file()
    except OSError:
        return False


def set_launch_on_startup(enabled: bool) -> bool:
    """Create or remove the Startup shortcut. Returns the resulting state."""
    if os.name != "nt":
        return False
    link = startup_shortcut()
    try:
        if enabled:
            _write_shortcut(link)
            return link.is_file()
        if link.exists():
            link.unlink()
        return False
    except Exception:
        log_exception("startup")
        return is_launch_on_startup()


def toggle_launch_on_startup() -> bool:
    return set_launch_on_startup(not is_launch_on_startup())


def _write_shortcut(link: Path) -> None:
    link.parent.mkdir(parents=True, exist_ok=True)
    root = project_root()
    preferred = root / "GordianKnot.bat"
    target = preferred if preferred.exists() else root / "run.bat"
    icon = ensure_application_icon()
    script = (
        "$shell = New-Object -ComObject WScript.Shell; "
        "$shortcut = $shell.CreateShortcut($env:GORDIAN_LINK); "
        "$shortcut.TargetPath = $env:GORDIAN_TARGET; "
        "$shortcut.Arguments = ''; "
        "$shortcut.WorkingDirectory = $env:GORDIAN_WORKDIR; "
        "$shortcut.Description = 'Gordian Knot'; "
        "$shortcut.IconLocation = $env:GORDIAN_ICON; "
        "$shortcut.Save()"
    )
    env = os.environ.copy()
    env["GORDIAN_LINK"] = str(link)
    env["GORDIAN_TARGET"] = str(target)
    env["GORDIAN_WORKDIR"] = str(root)
    env["GORDIAN_ICON"] = f"{icon},0" if icon else str(target)
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
            env=env,
            check=False,
            creationflags=flags,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=8,
        )
    except subprocess.TimeoutExpired:
        return
