# User Guide: From Idea to Video

> [中文](user-guide.zh-CN.md)

This project turns a small set of images and a spoken script into a vertical video with narration and captions. It never posts content automatically; it produces a local package for you to review and upload yourself.

## What you need

1. A computer with Python 3.11–3.13.
2. FFmpeg and FFprobe available on your system `PATH`. On Windows, use `VIDEO_STUDIO_FFMPEG` and `VIDEO_STUDIO_FFPROBE` when explicit paths are needed.
3. Tencent Cloud speech-synthesis credentials and a voice ID if you want automatic narration. Keep credentials in local `.env`; never share or commit them.
4. One image per scene. Images should not contain captions, watermarks, or logos.

## Create your first project

Open PowerShell in the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .

video-studio init children-story .\my-first-video --name "My First Video"
```

This creates `my-first-video`. For source-based commentary, use `classic-commentary` instead of `children-story`. If you already have one licensed video clip, use `single-clip-narration`.

## The three files to edit

Open `my-first-video\episodes\001-first-video\`:

- `brief.yaml` records the episode idea, audience, and review list.
- `episode.yaml` is the scene-by-scene script: narration, visual instruction, image filename, and hold time.
- `state\review.yaml` records human script, asset, and final-video approvals.

Start by replacing the placeholder text. Each `image` path in `episode.yaml` must match the real file path; for example, `assets/images/01-opening.png` belongs in that exact location.

## Narrate one video clip

`single-clip-narration` does not need a separate image for every scene. Put an already downloaded, licensed video in `assets/clips/`, then complete the `media` block in `episode.yaml`:

- `file`: local clip path;
- `trim_start_ms` and `trim_end_ms`: the selected source range;
- `source`: original asset page, platform, author, licence, and download date.

The complete original audio track is muted; source music, speech, and ambience are not retained. The render outputs only generated narration and optional BGM. Narration plus holds must fit inside the selected source range. The first version does not loop, extend, or assemble multiple clips.

## Recommended workflow

### 1. Write and validate the script

```powershell
video-studio validate .\my-first-video\episodes\001-first-video\episode.yaml
video-studio approve .\my-first-video\episodes\001-first-video\episode.yaml --stage script
```

Validation only checks structure. It does not create media or call a paid service. Run the approval command after a person has reviewed the script.

### 2. Add and review images

Place scene images in `assets/images/` and the cover image in `assets/cover/`. Check that no image is missing and that each one matches the script, then approve the assets:

```powershell
video-studio approve .\my-first-video\episodes\001-first-video\episode.yaml --stage assets
```

### 3. Configure and generate narration

Set Tencent `voice_type` in `series.yaml`. Copy `.env.example` to `.env` and set credentials. Start with the no-cost plan:

```powershell
video-studio synthesize .\my-first-video\episodes\001-first-video\episode.yaml --dry-run
```

Remove `--dry-run` only when the plan is correct; that command calls the speech provider and creates audio files.

### 4. Make captions and render

```powershell
video-studio timeline .\my-first-video\episodes\001-first-video\episode.yaml
video-studio captions .\my-first-video\episodes\001-first-video\episode.yaml
video-studio render .\my-first-video\episodes\001-first-video\episode.yaml
video-studio qa .\my-first-video\episodes\001-first-video\episode.yaml
```

`timeline` reads the real duration of every generated voice clip, so `captions` can stay in sync. Watch the full rendered video before final approval.

### 5. Final approval and local package

```powershell
video-studio approve .\my-first-video\episodes\001-first-video\episode.yaml --stage final
video-studio package .\my-first-video\episodes\001-first-video\episode.yaml
```

Find the final video and handoff files in `output/`. Upload them yourself; the project does not log in to or publish to any platform.

## Troubleshooting

- **FFmpeg is missing**: install FFmpeg and add it to `PATH`, or set `VIDEO_STUDIO_FFMPEG` and `VIDEO_STUDIO_FFPROBE`.
- **An image or audio file is missing**: compare the paths in `episode.yaml` with filenames in the project folder.
- **You are not ready to buy TTS**: finish the script and images first, and use `synthesize --dry-run`; configure a voice and credentials only when ready to produce audio.
- **The single clip is too short**: shorten narration, reduce holds, or select a longer continuous range. The default workflow does not loop source footage.
- **You need another voice provider**: Tencent is the default. Voice providers are isolated behind an adapter so developers can add one without changing scripts or rendering.
