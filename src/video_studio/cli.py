from __future__ import annotations

import json
import shutil
from pathlib import Path

import typer
import yaml

from .captions import write_captions
from .media import build_render_command, build_single_clip_render_command, file_sha256, toolchain, validate_single_clip_source, video_probe, write_run_report, run_render
from .project import initialise_project, load_brief, load_episode, load_project, project_root_for_episode, read_yaml
from .providers import resolve_voice_provider
from .timeline import build_timeline, write_timeline

app = typer.Typer(no_args_is_help=True, help="Portable pipeline for narrated image videos.")


def context(episode_path: Path):
    episode_path = episode_path.resolve()
    episode_root = episode_path.parent
    project_root = project_root_for_episode(episode_path)
    project = load_project(project_root / "series.yaml")
    episode = load_episode(episode_path)
    if episode.template != project.content_template:
        raise typer.BadParameter(f"Episode template {episode.template!r} does not match project template {project.content_template!r}.")
    return project_root, episode_root, project, episode


def require_assets(episode_root: Path, episode) -> list[str]:
    if episode.media:
        missing = [episode.media.file] if not (episode_root / episode.media.file).exists() else []
    else:
        missing = [shot.image for shot in episode.shots if shot.image is None or not (episode_root / shot.image).exists()]
    if not (episode_root / episode.publishing.cover_image).exists():
        missing.append(episode.publishing.cover_image)
    return missing


def review_path(episode_root: Path) -> Path:
    return episode_root / "state" / "review.yaml"


def review_state(episode_root: Path) -> dict:
    path = review_path(episode_root)
    if not path.exists():
        raise typer.BadParameter("Missing state/review.yaml. New projects must use the review gate.")
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def require_approval(episode_root: Path, field: str, message: str) -> None:
    if not review_state(episode_root).get(field, False):
        raise typer.BadParameter(message)


@app.command("templates")
def templates() -> None:
    """List the included content templates."""
    typer.echo("children-story\nclassic-commentary\nsingle-clip-narration")


@app.command("init")
def init_project(
    template: str = typer.Argument(..., help="children-story, classic-commentary, or single-clip-narration"),
    destination: Path = typer.Argument(...),
    name: str = typer.Option(..., help="Project or series name."),
) -> None:
    """Create a portable project skeleton without credentials or media."""
    try:
        root = initialise_project(template, destination, name)
    except ValueError as error:
        raise typer.BadParameter(str(error)) from error
    typer.echo(f"Created: {root}\nNext: edit series.yaml and episodes/001-first-video/brief.yaml, then add storyboard assets.")


@app.command("validate")
def validate(episode: Path = typer.Argument(..., exists=True, dir_okay=False)) -> None:
    """Validate only the project and content schemas; no external tools are required."""
    project_root, episode_root, project, manifest = context(episode)
    brief_path = episode_root / "brief.yaml"
    if brief_path.exists():
        brief = load_brief(brief_path)
        if brief.template != manifest.template:
            raise typer.BadParameter("brief.yaml template does not match episode.yaml.")
    typer.echo(f"Valid: {project.name} / {manifest.id} ({len(manifest.shots)} shots, {manifest.template})")


@app.command("review-status")
def review_status(episode: Path = typer.Argument(..., exists=True, dir_okay=False)) -> None:
    """Show the explicit human-review gates for an episode."""
    _, episode_root, _, _ = context(episode)
    typer.echo(yaml.safe_dump(review_state(episode_root), allow_unicode=True, sort_keys=False))


@app.command("approve")
def approve(
    episode: Path = typer.Argument(..., exists=True, dir_okay=False),
    stage: str = typer.Option(..., help="One of: script, assets, final."),
) -> None:
    """Record an explicit human approval; this command never generates media."""
    _, episode_root, _, _ = context(episode)
    fields = {"script": "script_approved", "assets": "assets_approved", "final": "final_approved"}
    if stage not in fields:
        raise typer.BadParameter("stage must be script, assets, or final.")
    state = review_state(episode_root)
    if stage == "assets" and not state.get("script_approved", False):
        raise typer.BadParameter("Approve the script before approving visual assets.")
    if stage == "final":
        if not state.get("assets_approved", False):
            raise typer.BadParameter("Approve visual assets before final approval.")
        report_path = episode_root / "runs" / "run-report.json"
        report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else {}
        if not report.get("checks", {}).get("passed", False):
            raise typer.BadParameter("Run video-studio qa successfully before final approval.")
    state[fields[stage]] = True
    if stage == "script":
        state["phase"] = "script_approved"
    elif stage == "assets":
        state["phase"] = "assets_approved"
    else:
        state["phase"] = "final_approved"
    review_path(episode_root).write_text(yaml.safe_dump(state, allow_unicode=True, sort_keys=False), encoding="utf-8")
    typer.echo(f"Approved: {stage}")


@app.command("check")
def check(episode: Path = typer.Argument(..., exists=True, dir_okay=False)) -> None:
    """Check that the approved manifest has all required image and audio assets."""
    _, episode_root, project, manifest = context(episode)
    missing = require_assets(episode_root, manifest)
    missing.extend(
        f"audio/{shot.id}.{project.voice.codec}"
        for shot in manifest.shots
        if not (episode_root / "audio" / f"{shot.id}.{project.voice.codec}").exists()
    )
    if missing:
        raise typer.BadParameter("Missing production assets: " + ", ".join(missing))
    typer.echo("Assets complete.")


@app.command("synthesize")
def synthesize(
    episode: Path = typer.Argument(..., exists=True, dir_okay=False),
    dry_run: bool = typer.Option(False, help="Print the plan without calling a provider."),
) -> None:
    """Generate one audio file per shot through the configured voice adapter."""
    _, episode_root, project, manifest = context(episode)
    if dry_run:
        typer.echo(f"Planned: {len(manifest.shots)} {project.voice.codec} files via {project.voice.provider}.")
        return
    require_approval(episode_root, "script_approved", "Script approval is required. Run video-studio approve <episode.yaml> --stage script after human review.")
    require_approval(episode_root, "assets_approved", "Asset approval is required before paid TTS. Run video-studio approve <episode.yaml> --stage assets after visual review.")
    provider = resolve_voice_provider(project.voice.provider)
    for shot in manifest.shots:
        provider.synthesize(project.voice, shot, episode_root / "audio" / f"{shot.id}.{project.voice.codec}")
    typer.echo(f"Created {len(manifest.shots)} audio files in {episode_root / 'audio'}.")


@app.command("timeline")
def timeline(episode: Path = typer.Argument(..., exists=True, dir_okay=False)) -> None:
    """Build the sole timing source from real audio durations."""
    _, episode_root, project, manifest = context(episode)
    data = build_timeline(manifest, episode_root, project.voice, toolchain()["ffprobe"])
    path = write_timeline(data, episode_root / "runs")
    typer.echo(f"Created: {path}")


@app.command("captions")
def captions(episode: Path = typer.Argument(..., exists=True, dir_okay=False)) -> None:
    """Create synchronized SRT captions from timeline.json."""
    _, episode_root, project, _ = context(episode)
    timeline_path = episode_root / "runs" / "timeline.json"
    if not timeline_path.exists():
        raise typer.BadParameter("Missing runs/timeline.json. Run video-studio timeline first.")
    data = json.loads(timeline_path.read_text(encoding="utf-8"))
    path = write_captions(data, project.subtitles, episode_root / "runs" / "captions.srt")
    typer.echo(f"Created: {path}")


@app.command("render")
def render(
    episode: Path = typer.Argument(..., exists=True, dir_okay=False),
    dry_run: bool = typer.Option(False, help="Print the FFmpeg command without rendering."),
) -> None:
    """Render images, narration, captions, and optional BGM through FFmpeg."""
    _, episode_root, project, manifest = context(episode)
    missing = require_assets(episode_root, manifest)
    if missing:
        raise typer.BadParameter("Missing storyboard assets: " + ", ".join(missing))
    require_approval(episode_root, "assets_approved", "Asset approval is required before rendering.")
    timeline_path = episode_root / "runs" / "timeline.json"
    captions_path = episode_root / "runs" / "captions.srt"
    if not timeline_path.exists() or not captions_path.exists():
        raise typer.BadParameter("Run timeline and captions before rendering.")
    data = json.loads(timeline_path.read_text(encoding="utf-8"))
    output = episode_root / "output" / f"{manifest.id}.mp4"
    if manifest.media:
        required_duration_ms = int(data[-1]["end_ms"]) - int(data[0]["start_ms"])
        try:
            validate_single_clip_source(manifest.media, episode_root, required_duration_ms, toolchain()["ffprobe"])
        except (FileNotFoundError, ValueError) as error:
            raise typer.BadParameter(str(error)) from error
        command = build_single_clip_render_command(project, episode_root, data, captions_path, output, manifest.media)
    else:
        command = build_render_command(project, episode_root, data, captions_path, output)
    if dry_run:
        typer.echo(" ".join(command))
        return
    run_render(command, output)
    artifacts = {"video": str(output)}
    if manifest.media:
        source_clip = episode_root / manifest.media.file
        artifacts["source_clip"] = {
            "file": str(source_clip),
            "sha256": file_sha256(source_clip),
            "selected_range_ms": {"start": manifest.media.trim_start_ms, "end": manifest.media.trim_end_ms},
            "source": manifest.media.source.model_dump(),
        }
    report = write_run_report(episode_root / "runs", command, artifacts, {"render": "passed"})
    typer.echo(f"Created: {output}\nReport: {report}")


@app.command("qa")
def qa(episode: Path = typer.Argument(..., exists=True, dir_okay=False)) -> None:
    """Verify output dimensions and decodability with FFprobe."""
    _, episode_root, project, manifest = context(episode)
    output = episode_root / "output" / f"{manifest.id}.mp4"
    if not output.exists():
        raise typer.BadParameter("Missing rendered MP4. Run video-studio render first.")
    probe = video_probe(output, toolchain()["ffprobe"])
    video_stream = next((stream for stream in probe.get("streams", []) if stream.get("codec_type") == "video"), None)
    if not video_stream:
        raise typer.BadParameter("Rendered output has no video stream.")
    checks = {"video_stream": True, "width": video_stream.get("width"), "height": video_stream.get("height"), "expected_width": project.output.width, "expected_height": project.output.height, "duration": probe.get("format", {}).get("duration")}
    checks["passed"] = checks["width"] == project.output.width and checks["height"] == project.output.height
    report = write_run_report(episode_root / "runs", [], {"video": str(output)}, checks)
    if not checks["passed"]:
        raise typer.BadParameter(f"Unexpected output dimensions: {checks['width']}x{checks['height']}")
    typer.echo(f"QA passed: {report}")


@app.command("package")
def package(
    episode: Path = typer.Argument(..., exists=True, dir_okay=False),
    overwrite: bool = typer.Option(False, help="Replace an existing local publish package."),
) -> None:
    """Create a local, publish-ready package; never publishes to a platform."""
    _, episode_root, _, manifest = context(episode)
    output = episode_root / "output" / f"{manifest.id}.mp4"
    cover = episode_root / manifest.publishing.cover_image
    if not output.exists() or not cover.exists():
        raise typer.BadParameter("Packaging requires the final MP4 and cover image.")
    require_approval(episode_root, "final_approved", "Final human approval is required before packaging.")
    destination = episode_root / "output" / "publish-package"
    if destination.exists() and not overwrite:
        raise typer.BadParameter("Publish package already exists. Re-run with --overwrite to replace it.")
    if destination.exists():
        shutil.rmtree(destination)
    destination.mkdir(parents=True)
    shutil.copy2(output, destination / output.name)
    shutil.copy2(cover, destination / cover.name)
    (destination / "publish.json").write_text(json.dumps(manifest.publishing.model_dump(), ensure_ascii=False, indent=2), encoding="utf-8")
    typer.echo(f"Created: {destination}")


@app.command("doctor")
def doctor() -> None:
    """Report optional media dependencies without exposing credentials."""
    try:
        tools = toolchain()
    except FileNotFoundError as error:
        typer.echo(f"media tools: missing ({error})")
    else:
        typer.echo(f"ffmpeg: {tools['ffmpeg']}\nffprobe: {tools['ffprobe']}")
    typer.echo("voice adapter: tencent (credentials are read from .env only at synthesis time)")


if __name__ == "__main__":
    app()
