# Architecture

> [中文](architecture.md)

## Purpose

Video Narrative Studio is a production engine rather than a collection of scripts for one account. It produces vertical videos from still or AI-generated images, narration, captions, and restrained animation. Picture books and classic-literature explainers are separate content templates.

## Layers

```text
templates                 creative structure, review lists, field examples
        ↓
series.yaml + brief.yaml  series defaults and episode intent/source
        ↓
episode.yaml              approved, renderable shot manifest
        ↓
video_studio/             orchestration, validation, timing, captions, render, QA, package
        ↓
providers/ + media.py     Tencent TTS and FFmpeg/FFprobe adapters
```

## Data contract

- `series.yaml` contains series-level defaults for output, voice, captions, rendering, visual style, and publishing. It never contains credentials.
- `brief.yaml` captures the episode topic and review criteria. The classic-commentary template also requires work, edition/source, scope, thesis, and evidence checks.
- `episode.yaml` is the only renderable content manifest. Every shot binds narration, subtitle, image path, visual focus, animation, and hold time.
- The single-clip mode uses `media` to record the local video, selected range, and source/licence; its original audio is always muted.
- `state/review.yaml` records explicit human approvals independently of creative data.
- `runs/` contains regenerated artifacts: audio timeline, captions, QA, and run report.

All manifests declare `schema_version`; incompatible future changes must use an explicit migration rather than silently guessing older data.

## Runtime and external tools

Python is the only production runtime. It validates data, orchestrates stages, and hosts provider adapters. Node/TypeScript is deliberately optional: add it later only as a visual review or task-dashboard UI that calls the Python CLI/API.

FFmpeg and FFprobe are discovered from `PATH`, or configured with:

```text
VIDEO_STUDIO_FFMPEG=C:\path\to\ffmpeg.exe
VIDEO_STUDIO_FFPROBE=C:\path\to\ffprobe.exe
```

Never store machine-specific paths in series or episode manifests.

## Provider boundaries

```text
VoiceProvider.synthesize(voice, shot, destination)
MediaRenderer.render(project, timeline, captions, output)
MediaProbe.duration(path)
ImageProvider.generate(request)       # future capability; manual import today
Publisher.package(manifest, assets)   # local package only today
```

The Tencent adapter isolates the SDK and the Windows cURL fallback. Adding another voice vendor should only require a new `VoiceProvider`; the template, timeline, captions, and renderer remain unchanged. FFmpeg settings are centralised in `media.py` for the same reason.

## Template rules

| Template | Required focus | Review gate |
|---|---|---|
| `children-story` | a child-scale problem, stable character anchors, emotional choice | age suitability, continuity, non-preachy resolution |
| `classic-commentary` | work/edition, scope, thesis, claims and evidence | source review, fact-vs-inference distinction, short necessary quotations |
| `single-clip-narration` | one licensed clip, selected range, source and licence | asset licence, narration must fit the range, complete source-audio mute |

Every template must compile to sequential shot IDs; that common contract enables shared media production.

## Quality and safety

Every render writes `runs/run-report.json` with its command, artifacts, and checks. Single-clip renders also record the source file hash, selected range, and licence attribution. Quality gates cover asset completeness, MP4 decodability, output dimensions, and caption/audio timing.

`state/review.yaml` is a hard human gate: script and asset approvals are required before paid TTS, asset approval is required before rendering, and successful QA plus final approval are required before packaging. Use `video-studio approve <episode.yaml> --stage <script|assets|final>` to record a decision.

The project does not automatically publish content. Treat code, fonts, music, examples, character designs, and rendered videos as separate licensing concerns.
