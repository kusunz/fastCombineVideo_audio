from __future__ import annotations

import random

from ..constants import MAX_FINAL_FADEOUT_SEC
from ..enums import PlaylistMode
from ..models import ProjectOptions, VideoPlan, VideoSegmentPlan, VideoSource


class VideoPlanError(Exception):
    pass


def _ordered_sources(sources: list[VideoSource], options: ProjectOptions) -> list[VideoSource]:
    if options.video_playlist_mode in (PlaylistMode.SEQUENTIAL, PlaylistMode.CUSTOM, PlaylistMode.LOOP):
        return list(sources)
    if options.video_playlist_mode == PlaylistMode.SHUFFLE:
        rng = random.Random(options.random_seed)
        shuffled = list(sources)
        rng.shuffle(shuffled)
        return shuffled
    return list(sources)


def _can_apply_pan(source: VideoSource, enable_pan: bool, multi_clip: bool) -> bool:
    if not enable_pan or not multi_clip:
        return False
    return source.duration >= 3.0


def build_video_plan(
    sources: list[VideoSource],
    options: ProjectOptions,
    target_duration: float,
) -> VideoPlan:
    if not sources:
        raise VideoPlanError("No video sources provided")
    if target_duration <= 0:
        raise VideoPlanError("Target duration must be greater than zero")

    ordered = _ordered_sources(sources, options)
    if not ordered:
        raise VideoPlanError("No video sources available after ordering")

    segments: list[VideoSegmentPlan] = []
    ordered_ids: list[str] = []
    output_cursor = 0.0
    final_trim_sec = 0.0
    multi_clip = len(ordered) > 1

    while output_cursor < target_duration:
        for source in ordered:
            if output_cursor >= target_duration:
                break
            start = 0.0
            end = source.duration
            next_total = output_cursor + source.duration
            trimmed = False
            pan_applied = _can_apply_pan(source, options.video_light_pan_enabled, multi_clip)

            if options.video_trim_last_clip and next_total > target_duration:
                end = max(0.0, target_duration - output_cursor)
                next_total = target_duration
                trimmed = True
                final_trim_sec = end

            segments.append(
                VideoSegmentPlan(
                    source_id=source.id,
                    start_sec=start,
                    end_sec=end,
                    output_start_sec=output_cursor,
                    output_end_sec=next_total,
                    trimmed=trimmed,
                    pan_applied=pan_applied,
                )
            )
            ordered_ids.append(source.id)
            output_cursor = next_total

            if not options.video_trim_last_clip and output_cursor >= target_duration:
                break

        if options.video_playlist_mode not in (PlaylistMode.LOOP, PlaylistMode.SHUFFLE):
            if output_cursor >= target_duration:
                break
            if len(ordered) == 0:
                break

    total_duration = output_cursor
    final_fadeout_sec = 0.0
    if options.video_final_fadeout_enabled:
        final_fadeout_sec = min(options.video_final_fadeout_sec, MAX_FINAL_FADEOUT_SEC, total_duration)

    return VideoPlan(
        ordered_source_ids=ordered_ids,
        segments=segments,
        total_duration_sec=total_duration,
        final_trim_sec=final_trim_sec,
        final_fadeout_sec=final_fadeout_sec,
    )
