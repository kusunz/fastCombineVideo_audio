from __future__ import annotations

import json
import os
from dataclasses import dataclass, field

from ..models import AudioSource, ProjectOptions, VideoSource
from ..services import probe_service
from ..utils.json_utils import ensure_json_suffix, ensure_parent_dir, options_from_dict, options_to_dict


@dataclass
class ProjectSnapshot:
    videos: list[VideoSource]
    audios: list[AudioSource]
    options: ProjectOptions
    warnings: list[str] = field(default_factory=list)


class ProjectServiceError(Exception):
    pass


def save_project(path: str, snapshot: ProjectSnapshot) -> str:
    path = ensure_json_suffix(path)
    ensure_parent_dir(path)

    payload = {
        "videos": [v.path for v in snapshot.videos],
        "audios": [a.path for a in snapshot.audios],
        "options": options_to_dict(snapshot.options),
    }

    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)

    return path


def load_project(path: str) -> ProjectSnapshot:
    if not os.path.exists(path):
        raise ProjectServiceError("Project file does not exist.")
    with open(path, "r", encoding="utf-8") as handle:
        payload = json.load(handle)

    options_data = payload.get("options", {})
    options = options_from_dict(options_data)

    warnings: list[str] = []

    videos: list[VideoSource] = []
    for idx, video_path in enumerate(payload.get("videos", [])):
        if not os.path.exists(video_path):
            warnings.append(f"Missing video: {video_path}")
            continue
        name = os.path.basename(video_path)
        source_id = f"video_{idx}"
        videos.append(probe_service.probe_video(video_path, source_id, name))

    audios: list[AudioSource] = []
    for idx, audio_path in enumerate(payload.get("audios", [])):
        if not os.path.exists(audio_path):
            warnings.append(f"Missing audio: {audio_path}")
            continue
        name = os.path.basename(audio_path)
        source_id = f"audio_{idx}"
        audios.append(probe_service.probe_audio(audio_path, source_id, name))

    if warnings:
        warnings.insert(0, "Some files were missing and were skipped.")

    return ProjectSnapshot(videos=videos, audios=audios, options=options, warnings=warnings)
