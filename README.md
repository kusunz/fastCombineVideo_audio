# still building

# Short Video Looper

Desktop app to build long-form MP4 videos by looping short video clips until the selected audio duration is covered.

## What The App Does

- Add multiple video sources and audio sources
- Analyze metadata with `ffprobe`
- Build audio and video timelines (sequential, shuffle, loop, custom order)
- Use audio duration as the source of truth for final output length
- Fill video timeline to match audio length and trim only the last video segment when needed
- Optional final video fadeout at tail (max 5 seconds)
- Optional light pan in multi-clip mode
- Export MP4 (`H.264` video + `AAC` audio)
- Save and load project JSON
- Show progress, stage status, warnings, and cancel support

## Tech Stack

- Python 3.11+
- PySide6 (desktop GUI)
- FFmpeg / FFprobe (media processing)

## Project Structure

- `src/main.py`: app entry point
- `src/app/ui/`: PySide6 UI
- `src/app/services/`: planners, probe, render orchestration
- `src/app/ffmpeg/`: command builder, runner, progress parsing
- `src/app/models.py`: app and planning models
- `src/app/state.py`: app state container

## Installation

1. Install Python 3.11+.
2. Install FFmpeg and ensure `ffmpeg` and `ffprobe` are available in PATH.
3. Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

4. Install dependencies:

```powershell
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

## Run

```powershell
python src/main.py
```

## Basic Usage

1. Add videos and audios.
2. Click `Analyze` or `Auto Build`.
3. Select output folder and output filename (`.mp4`).
4. Pick `Output Mode`:
- `Fast Join`: fastest path when copy is possible.
- `Smaller File`: re-encode final output to reduce file size.
5. Click `Render`.

## Notes

- Generated temp render assets are written under `temp/`.
- If render is slow, check output mode and quality preset.
- If media fails to process, verify file integrity and FFmpeg availability.
