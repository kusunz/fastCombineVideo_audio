from __future__ import annotations

from enum import Enum


class PlaylistMode(str, Enum):
    SEQUENTIAL = "sequential"
    SHUFFLE = "shuffle"
    LOOP = "loop"
    CUSTOM = "custom"


class TargetMode(str, Enum):
    REPEAT_COUNT = "repeat_count"
    TARGET_DURATION = "target_duration"


class AudioEndPolicy(str, Enum):
    FULL_TRACK_ONLY = "full_track_only"
    TAIL_CUT_WITH_CROSSFADE = "tail_cut_with_crossfade"
    TAIL_CUT_WITH_FADEOUT = "tail_cut_with_fadeout"
    TAIL_TO_SILENCE = "tail_to_silence"


class VideoAudioMode(str, Enum):
    MUTE = "mute"
    KEEP = "keep"
    MIX_UNDER_MUSIC = "mix_under_music"


class QualityPreset(str, Enum):
    FAST_PREVIEW = "fast_preview"
    STANDARD = "standard"
    HIGH = "high"


class OutputMode(str, Enum):
    FAST_JOIN = "fast_join"
    SMALLER_FILE = "smaller_file"
