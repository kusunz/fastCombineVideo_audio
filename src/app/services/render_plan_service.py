from __future__ import annotations

import os

from ..ffmpeg.command_builder import build_render_commands
from ..models import AudioPlan, AudioSource, ProjectOptions, RenderPlan, VideoPlan, VideoSource
from ..services.temp_asset_service import create_job_dir


class RenderPlanError(Exception):
    pass


def build_render_plan(
    project_id: str,
    options: ProjectOptions,
    audio_plan: AudioPlan,
    video_plan: VideoPlan,
    video_paths: dict[str, str],
    audio_paths: dict[str, str],
    base_profile: dict[str, float],
    video_metadata_by_id: dict[str, VideoSource] | None = None,
    audio_metadata_by_id: dict[str, AudioSource] | None = None,
) -> RenderPlan:
    if not options.output_dir:
        raise RenderPlanError("Output folder is required")
    if not options.output_filename:
        raise RenderPlanError("Output filename is required")

    base_dir = os.path.join(os.getcwd(), "temp")
    os.makedirs(base_dir, exist_ok=True)
    job_dir = create_job_dir(base_dir)

    commands, output_path, _assets = build_render_commands(
        job_dir,
        options,
        audio_plan,
        video_plan,
        video_paths,
        audio_paths,
        base_profile,
        video_metadata_by_id=video_metadata_by_id,
        audio_metadata_by_id=audio_metadata_by_id,
    )

    profile_label = f"{base_profile.get('width')}x{base_profile.get('height')}@{base_profile.get('fps')}"
    return RenderPlan(
        project_id=project_id,
        normalization_profile=profile_label,
        audio_plan=audio_plan,
        video_plan=video_plan,
        commands=commands,
        output_path=output_path,
        job_dir=job_dir,
    )
