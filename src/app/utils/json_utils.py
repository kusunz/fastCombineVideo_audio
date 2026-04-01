from __future__ import annotations

from dataclasses import asdict
from pathlib import Path

from ..enums import AudioEndPolicy, OutputMode, PlaylistMode, QualityPreset, TargetMode, VideoAudioMode
from ..models import ProjectOptions


def options_to_dict(options: ProjectOptions) -> dict:
    payload = asdict(options)
    payload["video_playlist_mode"] = options.video_playlist_mode.value
    payload["audio_playlist_mode"] = options.audio_playlist_mode.value
    payload["audio_target_mode"] = options.audio_target_mode.value
    payload["audio_end_policy"] = options.audio_end_policy.value
    payload["video_audio_mode"] = options.video_audio_mode.value
    payload["quality_preset"] = options.quality_preset.value
    payload["output_mode"] = options.output_mode.value
    return payload


def options_from_dict(data: dict) -> ProjectOptions:
    return ProjectOptions(
        video_playlist_mode=PlaylistMode(data.get("video_playlist_mode", PlaylistMode.SEQUENTIAL.value)),
        audio_playlist_mode=PlaylistMode(data.get("audio_playlist_mode", PlaylistMode.SEQUENTIAL.value)),
        audio_target_mode=TargetMode(data.get("audio_target_mode", TargetMode.REPEAT_COUNT.value)),
        audio_repeat_count=int(data.get("audio_repeat_count", 1)),
        audio_target_duration_sec=float(data.get("audio_target_duration_sec", 0.0)),
        audio_end_policy=AudioEndPolicy(data.get("audio_end_policy", AudioEndPolicy.FULL_TRACK_ONLY.value)),
        smart_ending_enabled=bool(data.get("smart_ending_enabled", False)),
        audio_fade_in_sec=float(data.get("audio_fade_in_sec", 0.0)),
        audio_fade_out_sec=float(data.get("audio_fade_out_sec", 0.0)),
        audio_volume=float(data.get("audio_volume", 1.0)),
        video_trim_last_clip=bool(data.get("video_trim_last_clip", True)),
        video_final_fadeout_enabled=bool(data.get("video_final_fadeout_enabled", False)),
        video_final_fadeout_sec=float(data.get("video_final_fadeout_sec", 2.0)),
        video_light_pan_enabled=bool(data.get("video_light_pan_enabled", False)),
        video_audio_mode=VideoAudioMode(data.get("video_audio_mode", VideoAudioMode.MUTE.value)),
        output_dir=str(data.get("output_dir", "")),
        output_filename=str(data.get("output_filename", "output.mp4")),
        quality_preset=QualityPreset(data.get("quality_preset", QualityPreset.STANDARD.value)),
        output_mode=OutputMode(data.get("output_mode", OutputMode.FAST_JOIN.value)),
        random_seed=data.get("random_seed"),
    )


def ensure_json_suffix(path: str) -> str:
    if path.lower().endswith(".json"):
        return path
    return f"{path}.json"


def ensure_parent_dir(path: str) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
