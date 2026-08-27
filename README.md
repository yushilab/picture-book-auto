# Video Narrative Studio

> [中文说明](README.zh-CN.md) · [Architecture (English)](docs/architecture.en.md) · [架构说明](docs/architecture.md) · [Project structure](PROJECT-STRUCTURE.md)

A tool that can generate images and narration scripts, then combine them into a video. Write what each scene says and shows, add the corresponding images, and the project uses the real voice duration to arrange scenes, create synced captions, render the video, and prepare local posting materials.

This repository contains:

- `video-studio`: a standalone Python CLI;
- `children-story` and `classic-commentary`: built-in content templates;
- `skills/video-narrative-studio/`: a Codex Skill that orchestrates the CLI.

This public repository contains no real series assets, account data, credentials, fonts, music, or rendered videos.

## Local content layout

Content productions are kept separate from the production toolchain:

- `series/`: active series; the local workspace currently contains Ella's Growth Diary, Little Bear Bobby, and Stock Fall Archive.
- `shared-assets/`: reusable cross-series resources such as music.
- `archive/legacy-episodes/`: archived projects formerly stored in the root `episodes/` folder.
- `src/`, `skills/`, and `scripts/`: the production engine, workflow, and helper scripts.

The remote repository keeps only the directory skeleton and documentation; local media, publishing files, and production intermediates remain ignored. See [PROJECT-STRUCTURE.md](PROJECT-STRUCTURE.md) for details.

## Design principles

```text
Content template → reviewed storyboard manifest → voice / image assets
→ audio timeline → captions → FFmpeg render → QA → local publish package
```

- Templates define how to create and review content; the engine only processes shots, media, and deliverables.
- Generated audio duration is the sole timing source; captions end with narration rather than visual hold time.
- External services are adapters: Tencent Cloud is the default TTS provider and FFmpeg is the default media engine.
- Paid APIs and publishing are opt-in; every production command is explicit.

## Start here

Requires Python 3.11–3.13 and FFmpeg/FFprobe on `PATH`. On Windows, set `VIDEO_STUDIO_FFMPEG` and `VIDEO_STUDIO_FFPROBE` to explicit executable paths when needed.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .

video-studio templates
video-studio init classic-commentary .\my-classics --name "My Classics"
video-studio validate .\my-classics\episodes\001-first-video\episode.yaml
video-studio synthesize .\my-classics\episodes\001-first-video\episode.yaml --dry-run
```

If you already have one licensed video clip, use this project type instead:

```powershell
video-studio init single-clip-narration .\my-clip-video --name "My Clip Narration"
```

This mode completely mutes the original audio, keeps the video picture, and adds your narration, captions, and optional BGM. It does not loop or assemble multiple clips by default.

For a plain-language walkthrough—from creating a project to exporting a video—read the [user guide](docs/user-guide.en.md). In short:

1. Run `init` to create a new project folder.
2. Put your idea in `brief.yaml`, then write the scene-by-scene script in `episode.yaml`.
3. Review the script, add images, and confirm the images match the script.
4. Configure a voice, generate audio, then let the project build captions and render the video.

Once the script and images are ready, run:

```powershell
video-studio approve <episode.yaml> --stage script
video-studio approve <episode.yaml> --stage assets
video-studio synthesize <episode.yaml>
video-studio timeline <episode.yaml>
video-studio captions <episode.yaml>
video-studio render <episode.yaml>
video-studio qa <episode.yaml>
video-studio approve <episode.yaml> --stage final
video-studio package <episode.yaml>
```

`package` creates a local handoff only; it never posts to a platform. See the [architecture guide](docs/architecture.en.md) for provider boundaries and template fields.

## External dependencies

| Capability | Default | Replacement boundary |
|---|---|---|
| Voice | Tencent Cloud TextToVoice (Python SDK, Windows cURL fallback) | `VoiceProvider` |
| Duration probe | FFprobe | media probe adapter |
| Video and captions | FFmpeg | media renderer adapter |
| Images | manual import | future `ImageProvider` |

Keep real credentials in local `.env` only—never commit them. Copy `.env.example` and configure Tencent credentials to use the default TTS adapter.

## Before publishing a project

Do not commit real `.env` files, unlicensed fonts, music, images, audio, rendered videos, or personal publishing copy. Confirm code and asset licenses separately. See the [public release checklist](docs/releasing-public.en.md).
