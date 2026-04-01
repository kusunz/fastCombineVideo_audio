from __future__ import annotations

import os
import random

from ..enums import PlaylistMode
from ..models import AudioPlan, ProjectOptions, VideoPlan
from ..validators import validate_options
from .audio_plan_service import AudioPlanError, build_audio_plan
from .video_plan_service import VideoPlanError, build_video_plan


class AutoBuildError(Exception):
    pass


def auto_build(
    videos,
    audios,
    options: ProjectOptions,
) -> tuple[AudioPlan, VideoPlan, list[str]]:
    if not videos:
        raise AutoBuildError("No videos provided")
    if not audios:
        raise AutoBuildError("No audios provided")

    validation = validate_options(options)
    if not validation.ok:
        raise AutoBuildError("\n".join(validation.errors))

    if options.audio_playlist_mode == PlaylistMode.SHUFFLE and options.random_seed is None:
        options.random_seed = random.randint(1, 1_000_000_000)

    if not options.output_dir:
        options.output_dir = os.path.dirname(videos[0].path)

    audio_plan = build_audio_plan(audios, options)
    video_plan = build_video_plan(videos, options, audio_plan.total_duration_sec)
    return audio_plan, video_plan, validation.warnings
