from __future__ import annotations

from dataclasses import dataclass

from ..enums import QualityPreset


@dataclass(frozen=True)
class QualitySettings:
    name: QualityPreset
    video_preset: str
    video_crf: int
    audio_bitrate: str


QUALITY_PRESETS: dict[QualityPreset, QualitySettings] = {
    QualityPreset.FAST_PREVIEW: QualitySettings(
        name=QualityPreset.FAST_PREVIEW,
        video_preset="veryfast",
        video_crf=28,
        audio_bitrate="128k",
    ),
    QualityPreset.STANDARD: QualitySettings(
        name=QualityPreset.STANDARD,
        video_preset="fast",
        video_crf=23,
        audio_bitrate="192k",
    ),
    QualityPreset.HIGH: QualitySettings(
        name=QualityPreset.HIGH,
        video_preset="slow",
        video_crf=18,
        audio_bitrate="256k",
    ),
}

