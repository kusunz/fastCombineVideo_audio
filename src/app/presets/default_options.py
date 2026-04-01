from __future__ import annotations

from ..enums import AudioEndPolicy, OutputMode, PlaylistMode, QualityPreset, TargetMode, VideoAudioMode
from ..models import ProjectOptions


def default_project_options() -> ProjectOptions:
    return ProjectOptions(
        video_playlist_mode=PlaylistMode.SEQUENTIAL,
        audio_playlist_mode=PlaylistMode.SEQUENTIAL,
        audio_target_mode=TargetMode.REPEAT_COUNT,
        audio_repeat_count=1,
        audio_target_duration_sec=0.0,
        audio_end_policy=AudioEndPolicy.FULL_TRACK_ONLY,
        smart_ending_enabled=False,
        audio_fade_in_sec=0.0,
        audio_fade_out_sec=0.0,
        audio_volume=1.0,
        video_trim_last_clip=True,
        video_final_fadeout_enabled=False,
        video_final_fadeout_sec=2.0,
        video_light_pan_enabled=False,
        video_audio_mode=VideoAudioMode.MUTE,
        output_dir="",
        output_filename="output.mp4",
        quality_preset=QualityPreset.STANDARD,
        output_mode=OutputMode.FAST_JOIN,
        random_seed=None,
    )
