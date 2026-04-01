from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .constants import MAX_FINAL_FADEOUT_SEC
from .enums import TargetMode
from .models import ProjectOptions


@dataclass
class ValidationResult:
    ok: bool
    errors: list[str]
    warnings: list[str]


def _is_writable_dir(path: str) -> bool:
    if not path:
        return False
    target = Path(path)
    if not target.exists() or not target.is_dir():
        return False
    try:
        test_file = target / ".write_test"
        test_file.write_text("ok", encoding="utf-8")
        test_file.unlink(missing_ok=True)
    except Exception:
        return False
    return True


def validate_options(options: ProjectOptions, require_output: bool = False) -> ValidationResult:
    errors: list[str] = []
    warnings: list[str] = []

    if options.audio_repeat_count <= 0:
        errors.append("Repeat count must be greater than zero.")

    if options.audio_target_mode == TargetMode.TARGET_DURATION and options.audio_target_duration_sec <= 0:
        errors.append("Target duration must be greater than zero.")

    if options.video_final_fadeout_sec > MAX_FINAL_FADEOUT_SEC:
        errors.append("Final fadeout exceeds max duration (5 sec).")

    if options.audio_volume <= 0:
        warnings.append("Audio volume is very low or zero.")

    if require_output:
        if not options.output_dir:
            errors.append("Output folder is required.")
        elif not _is_writable_dir(options.output_dir):
            errors.append("Output folder is not writable or does not exist.")
        if not options.output_filename:
            errors.append("Output filename is required.")

    return ValidationResult(ok=len(errors) == 0, errors=errors, warnings=warnings)
