from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from typing import Any

from ..models import AudioSource, VideoSource


@dataclass
class ProbeResult:
    video: VideoSource | None
    audio: AudioSource | None


class ProbeError(Exception):
    pass


def _parse_fraction(value: str) -> float:
    if not value:
        return 0.0
    if "/" not in value:
        try:
            return float(value)
        except ValueError:
            return 0.0
    parts = value.split("/")
    if len(parts) != 2:
        return 0.0
    try:
        numerator = float(parts[0])
        denominator = float(parts[1])
    except ValueError:
        return 0.0
    if denominator == 0:
        return 0.0
    return numerator / denominator


def _run_ffprobe(path: str) -> dict[str, Any]:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration:stream=index,codec_type,codec_name,width,height,r_frame_rate,avg_frame_rate,pix_fmt,channels,sample_rate,bit_rate",
        "-of",
        "json",
        path,
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise ProbeError(result.stderr.strip() or "ffprobe failed")
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise ProbeError("ffprobe returned invalid JSON") from exc


def probe_video(path: str, source_id: str, name: str) -> VideoSource:
    payload = _run_ffprobe(path)
    streams = payload.get("streams", [])
    format_info = payload.get("format", {})
    duration = float(format_info.get("duration") or 0.0)

    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    if not video_stream:
        raise ProbeError("No video stream found")

    has_audio = any(s for s in streams if s.get("codec_type") == "audio")
    fps = _parse_fraction(video_stream.get("avg_frame_rate") or video_stream.get("r_frame_rate") or "0")

    return VideoSource(
        id=source_id,
        path=path,
        name=name,
        duration=duration,
        width=int(video_stream.get("width") or 0),
        height=int(video_stream.get("height") or 0),
        fps=fps,
        codec=str(video_stream.get("codec_name") or ""),
        pixel_format=video_stream.get("pix_fmt"),
        has_audio=has_audio,
    )


def probe_audio(path: str, source_id: str, name: str) -> AudioSource:
    payload = _run_ffprobe(path)
    streams = payload.get("streams", [])
    format_info = payload.get("format", {})
    duration = float(format_info.get("duration") or 0.0)

    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not audio_stream:
        raise ProbeError("No audio stream found")

    bitrate_value = audio_stream.get("bit_rate") or format_info.get("bit_rate")
    bitrate = int(bitrate_value) if bitrate_value else None

    return AudioSource(
        id=source_id,
        path=path,
        name=name,
        duration=duration,
        sample_rate=int(audio_stream.get("sample_rate") or 0),
        channels=int(audio_stream.get("channels") or 0),
        codec=str(audio_stream.get("codec_name") or ""),
        bitrate=bitrate,
    )
