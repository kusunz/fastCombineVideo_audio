from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ProgressUpdate:
    ratio: float
    out_time_sec: float
    raw: dict[str, str]


def parse_progress_line(line: str) -> tuple[str, str] | None:
    if "=" not in line:
        return None
    key, value = line.split("=", 1)
    return key.strip(), value.strip()


def build_progress_update(payload: dict[str, str], total_duration: float | None) -> ProgressUpdate | None:
    if "out_time_ms" not in payload:
        return None
    try:
        out_time_ms = int(payload.get("out_time_ms", "0"))
    except ValueError:
        out_time_ms = 0
    out_time_sec = out_time_ms / 1_000_000.0
    ratio = 0.0
    if total_duration and total_duration > 0:
        ratio = min(1.0, max(0.0, out_time_sec / total_duration))
    return ProgressUpdate(ratio=ratio, out_time_sec=out_time_sec, raw=payload)
