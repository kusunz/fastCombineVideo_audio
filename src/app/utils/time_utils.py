from __future__ import annotations


def format_seconds(total_seconds: float) -> str:
    if total_seconds <= 0:
        return "0:00"
    seconds = int(round(total_seconds))
    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    secs = seconds % 60
    if hours > 0:
        return f"{hours}:{minutes:02d}:{secs:02d}"
    return f"{minutes}:{secs:02d}"
