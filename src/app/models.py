from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .enums import AudioEndPolicy, OutputMode, PlaylistMode, QualityPreset, TargetMode, VideoAudioMode


@dataclass
class VideoSource:
    id: str
    path: str
    name: str
    duration: float
    width: int
    height: int
    fps: float
    codec: str
    pixel_format: Optional[str]
    has_audio: bool


@dataclass
class AudioSource:
    id: str
    path: str
    name: str
    duration: float
    sample_rate: int
    channels: int
    codec: str
    bitrate: Optional[int]


@dataclass
class ProjectOptions:
    video_playlist_mode: PlaylistMode
    audio_playlist_mode: PlaylistMode
    audio_target_mode: TargetMode
    audio_repeat_count: int
    audio_target_duration_sec: float
    audio_end_policy: AudioEndPolicy
    smart_ending_enabled: bool
    audio_fade_in_sec: float
    audio_fade_out_sec: float
    audio_volume: float
    video_trim_last_clip: bool
    video_final_fadeout_enabled: bool
    video_final_fadeout_sec: float
    video_light_pan_enabled: bool
    video_audio_mode: VideoAudioMode
    output_dir: str
    output_filename: str
    quality_preset: QualityPreset
    output_mode: OutputMode = OutputMode.FAST_JOIN
    random_seed: Optional[int] = None


@dataclass
class AudioSegmentPlan:
    source_id: str
    start_sec: float
    end_sec: float
    output_start_sec: float
    output_end_sec: float
    cut_reason: str


@dataclass
class AudioPlan:
    ordered_source_ids: list[str]
    segments: list[AudioSegmentPlan]
    total_duration_sec: float
    policy_used: AudioEndPolicy


@dataclass
class VideoSegmentPlan:
    source_id: str
    start_sec: float
    end_sec: float
    output_start_sec: float
    output_end_sec: float
    trimmed: bool
    pan_applied: bool


@dataclass
class VideoPlan:
    ordered_source_ids: list[str]
    segments: list[VideoSegmentPlan]
    total_duration_sec: float
    final_trim_sec: float
    final_fadeout_sec: float


@dataclass
class RenderCommand:
    label: str
    args: list[str]
    progress_total_sec: float | None = None


@dataclass
class RenderPlan:
    project_id: str
    normalization_profile: str
    audio_plan: AudioPlan
    video_plan: VideoPlan
    commands: list[RenderCommand]
    output_path: str
    job_dir: str
