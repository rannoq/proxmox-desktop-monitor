"""Per-user Windows startup registration (no administrator rights required)."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
VALUE_NAME = "ProxmoxDesktopMonitor"


def startup_command():
    if getattr(sys, "frozen", False):
        args = [str(Path(sys.executable).resolve()), "--tray"]
    else:
        script = Path(__file__).resolve().parents[2] / "main.py"
        executable = Path(sys.executable)
        pythonw = executable.with_name("pythonw.exe")
        args = [str(pythonw if pythonw.exists() else executable), str(script), "--tray"]
    return subprocess.list2cmdline(args)


def set_startup(enabled: bool):
    if sys.platform != "win32":
        return
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as key:
        if enabled:
            winreg.SetValueEx(key, VALUE_NAME, 0, winreg.REG_SZ, startup_command())
        else:
            try:
                winreg.DeleteValue(key, VALUE_NAME)
            except FileNotFoundError:
                pass


def startup_enabled():
    if sys.platform != "win32":
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            return winreg.QueryValueEx(key, VALUE_NAME)[0] == startup_command()
    except FileNotFoundError:
        return False
