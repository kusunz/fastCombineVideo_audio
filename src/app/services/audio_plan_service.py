from __future__ import annotations

import random

from ..enums import AudioEndPolicy, PlaylistMode, TargetMode
from ..models import AudioPlan, AudioSegmentPlan, AudioSource, ProjectOptions


class AudioPlanError(Exception):
    pass


def _ordered_sources(sources: list[AudioSource], options: ProjectOptions) -> list[AudioSource]:
    if options.audio_playlist_mode in (PlaylistMode.SEQUENTIAL, PlaylistMode.CUSTOM, PlaylistMode.LOOP):
        return list(sources)
    if options.audio_playlist_mode == PlaylistMode.SHUFFLE:
        rng = random.Random(options.random_seed)
        shuffled = list(sources)
        rng.shuffle(shuffled)
        return shuffled
    return list(sources)


def _append_segment(
    segments: list[AudioSegmentPlan],
    ordered_ids: list[str],
    source_id: str,
    start_sec: float,
    end_sec: float,
    output_start: float,
    output_end: float,
    cut_reason: str,
) -> None:
    segments.append(
        AudioSegmentPlan(
            source_id=source_id,
            start_sec=start_sec,
            end_sec=end_sec,
            output_start_sec=output_start,
            output_end_sec=output_end,
            cut_reason=cut_reason,
        )
    )
    ordered_ids.append(source_id)


def build_audio_plan(sources: list[AudioSource], options: ProjectOptions) -> AudioPlan:
    if not sources:
        raise AudioPlanError("No audio sources provided")

    ordered = _ordered_sources(sources, options)
    if not ordered:
        raise AudioPlanError("No audio sources available after ordering")

    segments: list[AudioSegmentPlan] = []
    ordered_ids: list[str] = []
    output_cursor = 0.0

    def append_full(source: AudioSource) -> None:
        nonlocal output_cursor
        start = 0.0
        end = source.duration
        output_start = output_cursor
        output_end = output_cursor + source.duration
        _append_segment(
            segments,
            ordered_ids,
            source.id,
            start,
            end,
            output_start,
            output_end,
            cut_reason="full",
        )
        output_cursor = output_end

    if options.audio_target_mode == TargetMode.REPEAT_COUNT:
        repeat_count = max(1, options.audio_repeat_count)
        for _ in range(repeat_count):
            for source in ordered:
                append_full(source)
        policy_used = AudioEndPolicy.FULL_TRACK_ONLY
        return AudioPlan(
            ordered_source_ids=ordered_ids,
            segments=segments,
            total_duration_sec=output_cursor,
            policy_used=policy_used,
        )

    target_duration = options.audio_target_duration_sec
    if target_duration <= 0:
        raise AudioPlanError("Target duration must be greater than zero")

    smart_end = options.smart_ending_enabled
    policy_used = options.audio_end_policy if smart_end else AudioEndPolicy.FULL_TRACK_ONLY

    while output_cursor < target_duration:
        stop_planning = False
        for source in ordered:
            if output_cursor >= target_duration:
                break
            next_total = output_cursor + source.duration

            if not smart_end or policy_used == AudioEndPolicy.FULL_TRACK_ONLY:
                if next_total <= target_duration:
                    append_full(source)
                    continue
                append_full(source)
                stop_planning = True
                break

            if next_total <= target_duration:
                append_full(source)
                continue

            remaining = target_duration - output_cursor
            if policy_used in (AudioEndPolicy.TAIL_CUT_WITH_FADEOUT, AudioEndPolicy.TAIL_CUT_WITH_CROSSFADE):
                _append_segment(
                    segments,
                    ordered_ids,
                    source.id,
                    0.0,
                    remaining,
                    output_cursor,
                    target_duration,
                    cut_reason="tail_cut",
                )
                output_cursor = target_duration
                stop_planning = True
                break

            if policy_used == AudioEndPolicy.TAIL_TO_SILENCE:
                append_full(source)
                if output_cursor < target_duration:
                    _append_segment(
                        segments,
                        ordered_ids,
                        "silence",
                        0.0,
                        target_duration - output_cursor,
                        output_cursor,
                        target_duration,
                        cut_reason="silence",
                    )
                    output_cursor = target_duration
                stop_planning = True
                break

            stop_planning = True
            break

        if stop_planning:
            break

    return AudioPlan(
        ordered_source_ids=ordered_ids,
        segments=segments,
        total_duration_sec=output_cursor,
        policy_used=policy_used,
    )
