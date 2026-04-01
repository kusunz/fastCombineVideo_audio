from __future__ import annotations

import os
from pathlib import Path

from ..constants import MAX_FINAL_FADEOUT_SEC
from ..enums import OutputMode, QualityPreset, VideoAudioMode
from ..models import AudioPlan, AudioSource, ProjectOptions, RenderCommand, VideoPlan, VideoSource
from ..presets.quality_presets import QUALITY_PRESETS


class CommandBuildError(Exception):
    pass


def _quote_path(path: str) -> str:
    return path.replace("'", "'\\''")


def _normalize_concat_path(path: str) -> str:
    return Path(path).resolve().as_posix()


def _write_concat_list(path: Path, files: list[str]) -> None:
    lines = [f"file '{_quote_path(_normalize_concat_path(file))}'" for file in files]
    path.write_text("\n".join(lines), encoding="utf-8")


def _uses_filters(vf_filters: list[str], af_filters: list[str], mode: VideoAudioMode) -> tuple[bool, bool]:
    video_needs_encode = len(vf_filters) > 0
    audio_needs_encode = len(af_filters) > 0 or mode != VideoAudioMode.MUTE
    return video_needs_encode, audio_needs_encode


def _smaller_file_settings(quality_name: QualityPreset) -> tuple[str, int, str]:
    if quality_name == QualityPreset.FAST_PREVIEW:
        return "veryfast", 32, "96k"
    if quality_name == QualityPreset.HIGH:
        return "veryfast", 24, "160k"
    return "veryfast", 28, "128k"


def _matches_base_profile(video: VideoSource, base_profile: dict[str, float]) -> bool:
    base_width = int(base_profile.get("width") or 0)
    base_height = int(base_profile.get("height") or 0)
    base_fps = float(base_profile.get("fps") or 0.0)
    fps_matches = base_fps <= 0 or abs(video.fps - base_fps) < 0.01
    return (
        video.codec == "h264"
        and video.pixel_format == "yuv420p"
        and video.width == base_width
        and video.height == base_height
        and fps_matches
    )


def _can_passthrough_video(
    source: VideoSource | None,
    base_profile: dict[str, float],
    unique_video_source_count: int,
) -> bool:
    if source is None or unique_video_source_count != 1:
        return False
    return _matches_base_profile(source, base_profile)


def _can_passthrough_audio(source: AudioSource | None, path: str, unique_audio_source_count: int) -> bool:
    if source is None or unique_audio_source_count != 1:
        return False
    return (
        source.codec == "aac"
        and source.sample_rate == 48000
        and source.channels == 2
        and Path(path).suffix.lower() in {".m4a", ".mp4"}
    )


def build_render_commands(
    job_dir: str,
    options: ProjectOptions,
    audio_plan: AudioPlan,
    video_plan: VideoPlan,
    video_sources_by_id: dict[str, str],
    audio_sources_by_id: dict[str, str],
    base_profile: dict[str, float],
    video_metadata_by_id: dict[str, VideoSource] | None = None,
    audio_metadata_by_id: dict[str, AudioSource] | None = None,
) -> tuple[list[RenderCommand], str, dict[str, str]]:
    commands: list[RenderCommand] = []
    job = Path(job_dir)
    quality = QUALITY_PRESETS[options.quality_preset]

    normalized_videos: dict[str, str] = {}
    normalized_audios: dict[str, str] = {}
    normalized_video_audios: dict[str, str] = {}

    norm_video_dir = job / "normalized_videos"
    norm_audio_dir = job / "normalized_audios"
    norm_video_audio_dir = job / "normalized_video_audios"
    concat_dir = job / "concat_lists"
    intermediate_dir = job / "intermediate"

    base_width = int(base_profile.get("width") or 0)
    base_height = int(base_profile.get("height") or 0)
    base_fps = float(base_profile.get("fps") or 0.0)
    unique_video_source_count = len(video_sources_by_id)
    unique_audio_source_count = len(audio_sources_by_id)

    for source_id, path in video_sources_by_id.items():
        source = (video_metadata_by_id or {}).get(source_id)
        if _can_passthrough_video(source, base_profile, unique_video_source_count):
            normalized_videos[source_id] = path
        else:
            output_path = norm_video_dir / f"{source_id}.mp4"
            normalized_videos[source_id] = str(output_path)
            vf_parts = []
            if base_width > 0 and base_height > 0:
                vf_parts.append(f"scale={base_width}:{base_height}:force_original_aspect_ratio=decrease")
                vf_parts.append(f"pad={base_width}:{base_height}:(ow-iw)/2:(oh-ih)/2")
            if base_fps > 0:
                vf_parts.append(f"fps={base_fps}")
            vf_parts.append("format=yuv420p")
            normalize_video_args = [
                "ffmpeg",
                "-y",
                "-i",
                path,
                "-vf",
                ",".join(vf_parts),
                "-an",
                "-c:v",
                "libx264",
                "-preset",
                quality.video_preset,
                "-crf",
                str(quality.video_crf),
                str(output_path),
            ]
            commands.append(RenderCommand(label=f"normalize_video:{source_id}", args=normalize_video_args))

        if options.video_audio_mode != VideoAudioMode.MUTE:
            audio_out = norm_video_audio_dir / f"{source_id}.m4a"
            normalized_video_audios[source_id] = str(audio_out)
            normalize_video_audio_args = [
                "ffmpeg",
                "-y",
                "-i",
                path,
                "-vn",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-c:a",
                "aac",
                "-b:a",
                quality.audio_bitrate,
                str(audio_out),
            ]
            commands.append(
                RenderCommand(label=f"normalize_video_audio:{source_id}", args=normalize_video_audio_args)
            )

    for source_id, path in audio_sources_by_id.items():
        source = (audio_metadata_by_id or {}).get(source_id)
        if _can_passthrough_audio(source, path, unique_audio_source_count):
            normalized_audios[source_id] = path
        else:
            output_path = norm_audio_dir / f"{source_id}.m4a"
            normalized_audios[source_id] = str(output_path)
            normalize_audio_args = [
                "ffmpeg",
                "-y",
                "-i",
                path,
                "-map",
                "0:a:0",
                "-vn",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-c:a",
                "aac",
                "-b:a",
                quality.audio_bitrate,
                str(output_path),
            ]
            commands.append(RenderCommand(label=f"normalize_audio:{source_id}", args=normalize_audio_args))

    audio_segment_files: list[str] = []
    for idx, segment in enumerate(audio_plan.segments):
        if segment.cut_reason == "silence":
            silence_path = intermediate_dir / f"silence_{idx}.m4a"
            duration = max(0.0, segment.output_end_sec - segment.output_start_sec)
            silence_args = [
                "ffmpeg",
                "-y",
                "-f",
                "lavfi",
                "-i",
                "anullsrc=channel_layout=stereo:sample_rate=48000",
                "-t",
                f"{duration:.3f}",
                "-c:a",
                "aac",
                "-b:a",
                quality.audio_bitrate,
                str(silence_path),
            ]
            commands.append(RenderCommand(label=f"silence:{idx}", args=silence_args))
            audio_segment_files.append(str(silence_path))
            continue

        source_path = normalized_audios.get(segment.source_id)
        if not source_path:
            raise CommandBuildError(f"Missing normalized audio for {segment.source_id}")

        if segment.cut_reason == "tail_cut":
            cut_path = intermediate_dir / f"audio_cut_{idx}.m4a"
            duration = max(0.0, segment.end_sec - segment.start_sec)
            audio_cut_args = [
                "ffmpeg",
                "-y",
                "-i",
                source_path,
                "-t",
                f"{duration:.3f}",
                "-c:a",
                "aac",
                "-b:a",
                quality.audio_bitrate,
                str(cut_path),
            ]
            commands.append(RenderCommand(label=f"audio_cut:{idx}", args=audio_cut_args))
            audio_segment_files.append(str(cut_path))
        else:
            audio_segment_files.append(source_path)

    audio_concat_list = concat_dir / "audio_concat.txt"
    _write_concat_list(audio_concat_list, audio_segment_files)
    audio_concat_path = intermediate_dir / "audio_concat.m4a"
    audio_concat_args = [
        "ffmpeg",
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(audio_concat_list),
        "-c",
        "copy",
        str(audio_concat_path),
    ]
    commands.append(RenderCommand(label="audio_concat", args=audio_concat_args))

    video_segment_files: list[str] = []
    video_audio_segment_files: list[str] = []
    for idx, segment in enumerate(video_plan.segments):
        source_path = normalized_videos.get(segment.source_id)
        if not source_path:
            raise CommandBuildError(f"Missing normalized video for {segment.source_id}")

        duration = max(0.0, segment.end_sec - segment.start_sec)
        pan_filter = None
        if segment.pan_applied:
            pan_filter = (
                "crop=iw*0.98:ih*0.98:x='(iw-ow)*0.5+(iw-ow)*0.1*sin(2*PI*t/8)'"
                ":y='(ih-oh)*0.5',scale=iw:ih"
            )

        if segment.trimmed or segment.pan_applied:
            video_seg_path = intermediate_dir / f"video_seg_{idx}.mp4"
            video_seg_args = ["ffmpeg", "-y", "-i", source_path, "-t", f"{duration:.3f}"]
            if pan_filter:
                video_seg_args.extend(["-vf", pan_filter])
            video_seg_args.extend(
                [
                    "-c:v",
                    "libx264",
                    "-preset",
                    quality.video_preset,
                    "-crf",
                    str(quality.video_crf),
                    "-an",
                    str(video_seg_path),
                ]
            )
            commands.append(RenderCommand(label=f"video_seg:{idx}", args=video_seg_args))
            video_segment_files.append(str(video_seg_path))
        else:
            video_segment_files.append(source_path)

        if options.video_audio_mode != VideoAudioMode.MUTE:
            video_audio_path = normalized_video_audios.get(segment.source_id)
            if not video_audio_path:
                raise CommandBuildError(f"Missing normalized video audio for {segment.source_id}")
            if segment.trimmed:
                video_audio_cut_path = intermediate_dir / f"video_audio_cut_{idx}.m4a"
                video_audio_cut_args = [
                    "ffmpeg",
                    "-y",
                    "-i",
                    video_audio_path,
                    "-t",
                    f"{duration:.3f}",
                    "-c:a",
                    "aac",
                    "-b:a",
                    quality.audio_bitrate,
                    str(video_audio_cut_path),
                ]
                commands.append(RenderCommand(label=f"video_audio_cut:{idx}", args=video_audio_cut_args))
                video_audio_segment_files.append(str(video_audio_cut_path))
            else:
                video_audio_segment_files.append(video_audio_path)

    video_concat_list = concat_dir / "video_concat.txt"
    _write_concat_list(video_concat_list, video_segment_files)
    video_concat_path = intermediate_dir / "video_concat.mp4"
    video_concat_args = [
        "ffmpeg",
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(video_concat_list),
        "-map",
        "0:v:0",
        "-an",
        "-c",
        "copy",
        str(video_concat_path),
    ]
    commands.append(RenderCommand(label="video_concat", args=video_concat_args))

    output_path = os.path.join(options.output_dir, options.output_filename)

    video_audio_concat_path = None
    if options.video_audio_mode != VideoAudioMode.MUTE:
        video_audio_concat_list = concat_dir / "video_audio_concat.txt"
        _write_concat_list(video_audio_concat_list, video_audio_segment_files)
        video_audio_concat_path = intermediate_dir / "video_audio_concat.m4a"
        video_audio_concat_args = [
            "ffmpeg",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(video_audio_concat_list),
            "-c",
            "copy",
            str(video_audio_concat_path),
        ]
        commands.append(RenderCommand(label="video_audio_concat", args=video_audio_concat_args))

    vf_filters: list[str] = []
    if options.video_final_fadeout_enabled:
        fade_dur = min(options.video_final_fadeout_sec, MAX_FINAL_FADEOUT_SEC, video_plan.total_duration_sec)
        if fade_dur > 0:
            fade_start = max(0.0, video_plan.total_duration_sec - fade_dur)
            vf_filters.append(f"fade=t=out:st={fade_start:.3f}:d={fade_dur:.3f}")

    af_filters: list[str] = []
    if options.audio_fade_in_sec > 0:
        af_filters.append(f"afade=t=in:st=0:d={options.audio_fade_in_sec:.3f}")
    if options.audio_fade_out_sec > 0:
        fade_out_start = max(0.0, audio_plan.total_duration_sec - options.audio_fade_out_sec)
        af_filters.append(f"afade=t=out:st={fade_out_start:.3f}:d={options.audio_fade_out_sec:.3f}")
    if options.audio_volume != 1.0:
        af_filters.append(f"volume={options.audio_volume:.3f}")

    video_needs_encode, audio_needs_encode = _uses_filters(vf_filters, af_filters, options.video_audio_mode)
    if options.output_mode == OutputMode.SMALLER_FILE:
        video_needs_encode = True
        audio_needs_encode = True

    final_video_preset = quality.video_preset
    final_video_crf = quality.video_crf
    final_audio_bitrate = quality.audio_bitrate
    if options.output_mode == OutputMode.SMALLER_FILE:
        final_video_preset, final_video_crf, final_audio_bitrate = _smaller_file_settings(options.quality_preset)

    final_args = ["ffmpeg", "-y", "-i", str(video_concat_path), "-i", str(audio_concat_path)]
    if options.video_audio_mode != VideoAudioMode.MUTE and video_audio_concat_path:
        final_args.extend(["-i", str(video_audio_concat_path)])

    if vf_filters:
        final_args.extend(["-vf", ",".join(vf_filters)])

    if options.video_audio_mode == VideoAudioMode.MUTE:
        final_args.extend(["-map", "0:v:0", "-map", "1:a:0"])
        if af_filters:
            final_args.extend(["-af", ",".join(af_filters)])

        if video_needs_encode:
            final_args.extend(["-c:v", "libx264", "-preset", final_video_preset, "-crf", str(final_video_crf)])
        else:
            final_args.extend(["-c:v", "copy"])

        if audio_needs_encode:
            final_args.extend(["-c:a", "aac", "-b:a", final_audio_bitrate])
        else:
            final_args.extend(["-c:a", "copy"])

        final_args.extend(["-shortest", "-progress", "pipe:1", str(output_path)])
    else:
        music_chain = ",".join(af_filters) if af_filters else "anull"
        video_gain = "volume=0.3" if options.video_audio_mode == VideoAudioMode.MIX_UNDER_MUSIC else "volume=1.0"
        filter_complex = (
            f"[1:a]{music_chain}[music];"
            f"[2:a]{video_gain}[va];"
            "[music][va]amix=inputs=2:duration=first:dropout_transition=2[aout]"
        )
        final_args.extend(["-filter_complex", filter_complex, "-map", "0:v:0", "-map", "[aout]"])

        if video_needs_encode:
            final_args.extend(["-c:v", "libx264", "-preset", final_video_preset, "-crf", str(final_video_crf)])
        else:
            final_args.extend(["-c:v", "copy"])

        final_args.extend(["-c:a", "aac", "-b:a", final_audio_bitrate, "-shortest", "-progress", "pipe:1", str(output_path)])

    commands.append(
        RenderCommand(
            label="final_mux",
            args=final_args,
            progress_total_sec=video_plan.total_duration_sec,
        )
    )

    return commands, output_path, {
        "audio_concat": str(audio_concat_path),
        "video_concat": str(video_concat_path),
    }

