---
name: video-narrative-studio
description: Plan, review, and produce narrated image videos or single-clip narration videos with the Video Narrative Studio CLI. Use when creating picture-book videos, classic-literature explainers, or an already licensed video clip with new narration, synchronized captions, FFmpeg rendering, quality checks, and a local publish package.
---

# Video Narrative Studio

Use the repository CLI as the production authority. Do not recreate per-episode PowerShell render scripts or hard-code FFmpeg paths.

## Start safely

1. Run `video-studio doctor` and `video-studio templates`.
2. For a new series, run `video-studio init <children-story|classic-commentary|single-clip-narration> <directory> --name <name>`.
3. Read `series.yaml`, the episode `brief.yaml`, and `episode.yaml` before generating anything.
4. Run `video-studio validate <episode.yaml>` before production.

If the CLI is unavailable, install the repository into its virtual environment with `python -m pip install -e .`. Keep provider credentials in `.env`; never place them in a manifest, prompt, output, or commit.

## Choose the template

- Use `children-story` for a single visible child-scale problem, consistent character anchors, an emotional choice, and a warm resolution.
- Use `classic-commentary` for an interpretation of a work or chapter. Require a work, edition/source, scope, thesis, and evidence review before scripting.
- Use `single-clip-narration` for one already downloaded, licensed video. Record its source page, platform, author, licence, and download date; keep the script within the selected clip range.

Read [content template rules](references/content-templates.md) when choosing or writing a template.

## Production workflow

1. Turn the brief into an `episode.yaml` where every narration line, visual focus, visual asset or clip context, animation cue, and hold is attached to one continuous shot ID.
2. Ask for explicit human approval of the script before any paid TTS request. For classic commentary, also require source/claim review.
3. For image templates, generate or import no-text images; for single-clip narration, place one licensed local clip in `assets/clips/` and complete its `media.source` record. Ask for visual approval before synthesis.
4. Use `video-studio synthesize <episode.yaml> --dry-run` to confirm the voice plan. Only then use `synthesize` without `--dry-run`.
5. Run `timeline`, then `captions`, then `render`, `qa`, and `package` in order.
6. Treat `output/publish-package/` as a reviewable local handoff. Do not auto-publish to any platform.

## Quality rules

- Real generated audio is the only timing source; do not invent fixed shot timing after synthesis.
- Keep images free of in-image text, watermarks, and logos; apply captions and cover text in post-production.
- For a single clip, mute the complete source audio; do not attempt to keep ambience while removing only music. Do not loop or assemble multiple clips by default.
- Run `check` before rendering and `qa` after rendering.
- Preserve `brief.yaml`, `episode.yaml`, assets, audio, `runs/`, and the final local package for reproducibility.
- Do not use lengthy copyrighted passages. For commentary, distinguish source facts from interpretation and cite/check the chosen edition.
