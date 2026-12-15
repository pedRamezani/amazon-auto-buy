"""Terminal logging and audible alerts."""

import datetime
import shutil
import subprocess


def log(msg: str) -> None:
    """Print a timestamped message."""
    timestamp = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
    print(f"[{timestamp}] {msg}", flush=True)


def alert(msg: str) -> None:
    """Log, plus sound and voice on macOS. Never raises: it runs right after an order click."""
    log(msg)
    for command in (["afplay", "/System/Library/Sounds/Glass.aiff"], ["say", msg]):
        executable = shutil.which(command[0])
        if executable is None:
            continue
        try:
            subprocess.Popen([executable, *command[1:]])  # noqa: S603
        except OSError as e:
            log(f"Could not play alert: {e}")
