from __future__ import annotations

from dataclasses import dataclass, field

from .models import AudioPlan, AudioSource, ProjectOptions, VideoPlan, VideoSource


@dataclass
class AppState:
    videos: list[VideoSource] = field(default_factory=list)
    audios: list[AudioSource] = field(default_factory=list)
    options: ProjectOptions | None = None
    audio_plan: AudioPlan | None = None
    video_plan: VideoPlan | None = None
    selected_video_index: int | None = None
    selected_audio_index: int | None = None
    status_message: str = ""
    warnings: list[str] = field(default_factory=list)
