from __future__ import annotations

import threading
from pathlib import Path

from ..ffmpeg.runner import CommandError, run_command
from ..models import RenderPlan


class RenderService:
    def __init__(self) -> None:
        self._cancel_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._running = False

    @property
    def is_running(self) -> bool:
        return self._running

    def cancel(self) -> None:
        if self._running:
            self._cancel_event.set()

    def start(
        self,
        plan: RenderPlan,
        on_progress,
        on_stage,
        on_complete,
        on_error,
    ) -> None:
        if self._running:
            return
        self._cancel_event.clear()
        self._running = True

        def runner() -> None:
            try:
                for command in plan.commands:
                    if self._cancel_event.is_set():
                        raise CommandError("Render cancelled")
                    on_stage(command.label)
                    safe_label = command.label.replace(":", "_").replace("/", "_")
                    log_path = Path(plan.job_dir) / "logs" / f"{safe_label}.log"

                    def progress_callback(update):
                        on_progress(update, command.label)

                    run_command(
                        command.args,
                        log_path,
                        progress_total=command.progress_total_sec,
                        on_progress=progress_callback,
                        cancel_flag=self._cancel_event,
                    )
                on_complete(plan.output_path)
            except Exception as exc:
                on_error(str(exc))
            finally:
                self._running = False

        self._thread = threading.Thread(target=runner, daemon=True)
        self._thread.start()
