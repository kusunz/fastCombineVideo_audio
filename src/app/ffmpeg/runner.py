from __future__ import annotations

import subprocess
import threading
from pathlib import Path

from .progress_parser import ProgressUpdate, build_progress_update, parse_progress_line


class CommandError(Exception):
    pass


def run_command(
    args: list[str],
    log_path: Path,
    progress_total: float | None = None,
    on_progress=None,
    cancel_flag: threading.Event | None = None,
) -> None:
    with log_path.open("w", encoding="utf-8") as log_file:
        process = subprocess.Popen(
            args,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        progress_payload: dict[str, str] = {}
        try:
            for line in process.stdout or []:
                if cancel_flag and cancel_flag.is_set():
                    process.kill()
                    raise CommandError("Command cancelled")
                log_file.write(line)
                log_file.flush()
                parsed = parse_progress_line(line.strip())
                if parsed:
                    key, value = parsed
                    progress_payload[key] = value
                    if key == "progress":
                        update = build_progress_update(progress_payload, progress_total)
                        if update and on_progress:
                            on_progress(update)
                        progress_payload = {}
        finally:
            process.wait()
        if process.returncode != 0:
            raise CommandError(f"Command failed with exit code {process.returncode}")

