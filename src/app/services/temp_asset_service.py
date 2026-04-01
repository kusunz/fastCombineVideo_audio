from __future__ import annotations

import os
import uuid


def create_job_dir(base_dir: str) -> str:
    job_id = uuid.uuid4().hex
    job_dir = os.path.join(base_dir, job_id)
    os.makedirs(job_dir, exist_ok=True)
    for name in ["normalized_videos", "normalized_audios", "concat_lists", "intermediate", "logs"]:
        os.makedirs(os.path.join(job_dir, name), exist_ok=True)
    return job_dir
