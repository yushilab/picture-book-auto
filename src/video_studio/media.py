from __future__ import annotations

import json
import os
import shutil
import subprocess
from hashlib import sha256
from datetime import UTC, datetime
from pathlib import Path

from .models import ProjectConfig, SingleClipMedia


def find_tool(name: str, environment_name: str) -> str:
    configured = os.getenv(environment_name, "").strip()
    if configured:
        if not Path(configured).exists():
            raise FileNotFoundError(f"{environment_name} points to a missing file: {configured}")
        return configured
    resolved = shutil.which(name) or shutil.which(f"{name}.exe")
    if not resolved:
        raise FileNotFoundError(f"{name} was not found. Add it to PATH or set {environment_name}.")
    return resolved


def toolchain() -> dict[str, str]:
    return {"ffmpeg": find_tool("ffmpeg", "VIDEO_STUDIO_FFMPEG"), "ffprobe": find_tool("ffprobe", "VIDEO_STUDIO_FFPROBE")}


def subtitle_style(config: ProjectConfig) -> str:
    value = config.subtitles
    bold = 1 if value.bold else 0
    return (
        f"FontName={value.font_name},FontSize={value.font_size},Bold={bold},"
        f"PrimaryColour={value.primary_ass_color},OutlineColour={value.outline_ass_color},"
        f"BorderStyle=1,Outline={value.outline_width},Shadow={value.shadow},"
        f"Alignment={value.alignment},MarginL={value.margin_left},"
        f"MarginR={value.margin_right},MarginV={value.margin_v}"
    )


def _subtitle_filter_path(path: Path) -> str:
    return str(path.resolve()).replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def build_render_command(project: ProjectConfig, episode_root: Path, timeline: list[dict], captions: Path, output: Path) -> list[str]:
    ffmpeg = toolchain()["ffmpeg"]
    args = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error"]
    filters: list[str] = []
    video_labels: list[str] = []
    audio_labels: list[str] = []
    for index, item in enumerate(timeline):
        duration_ms = int(item["end_ms"]) - int(item["start_ms"])
        narration_ms = int(item["narration_end_ms"]) - int(item["start_ms"])
        duration = duration_ms / 1000
        hold = max(0, (duration_ms - narration_ms) / 1000)
        image = episode_root / item["image"]
        audio = episode_root / item["audio"]
        args.extend(["-loop", "1", "-framerate", str(project.output.fps), "-t", f"{duration:.3f}", "-i", str(image), "-i", str(audio)])
        video_input = index * 2
        audio_input = video_input + 1
        filters.append(
            f"[{video_input}:v]scale={project.output.width}:{project.output.height}:force_original_aspect_ratio=increase,"
            f"crop={project.output.width}:{project.output.height},"
            f"zoompan=z='min(zoom+{project.render.zoom_rate},{project.render.zoom_max})':"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:"
            f"s={project.output.width}x{project.output.height}:fps={project.output.fps},"
            f"trim=duration={duration:.3f},setpts=PTS-STARTPTS[v{index}]"
        )
        filters.append(f"[{audio_input}:a]apad=pad_dur={hold:.3f},atrim=duration={duration:.3f},asetpts=PTS-STARTPTS[a{index}]")
        video_labels.append(f"[v{index}]")
        audio_labels.append(f"[a{index}]")
    filters.append("".join(video_labels) + f"concat=n={len(timeline)}:v=1:a=0[video]")
    filters.append("".join(audio_labels) + f"concat=n={len(timeline)}:v=0:a=1[narration]")
    audio_output = "[narration]"
    if project.render.bgm:
        bgm = (episode_root.parent.parent / project.render.bgm).resolve()
        total = (int(timeline[-1]["end_ms"]) - int(timeline[0]["start_ms"])) / 1000
        args.extend(["-stream_loop", "-1", "-i", str(bgm)])
        bgm_input = len(timeline) * 2
        filters.append(f"[{bgm_input}:a]atrim=duration={total:.3f},volume={project.render.bgm_volume}[bgm]")
        filters.append("[narration][bgm]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[audio]")
        audio_output = "[audio]"
    filters.append(f"[video]subtitles='{_subtitle_filter_path(captions)}':force_style='{subtitle_style(project)}'[videoout]")
    args.extend(["-filter_complex", ";".join(filters), "-map", "[videoout]", "-map", audio_output, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-c:a", "aac", "-b:a", "192k", "-pix_fmt", "yuv420p", "-r", str(project.output.fps), "-movflags", "+faststart", str(output)])
    return args


def validate_single_clip_source(media: SingleClipMedia, episode_root: Path, required_duration_ms: int, ffprobe: str) -> Path:
    clip = episode_root / media.file
    if not clip.exists():
        raise FileNotFoundError(f"Missing source clip: {clip}")
    probe = video_probe(clip, ffprobe)
    available_ms = round(float(probe.get("format", {}).get("duration", 0)) * 1000)
    if media.trim_end_ms > available_ms:
        raise ValueError(f"Selected clip range ends at {media.trim_end_ms}ms, but source video is only {available_ms}ms long.")
    if required_duration_ms > media.duration_ms:
        raise ValueError(
            f"Narration and holds require {required_duration_ms}ms, but the selected clip range provides only {media.duration_ms}ms. "
            "Shorten the script, reduce holds, or choose a longer range."
        )
    return clip


def build_single_clip_render_command(
    project: ProjectConfig,
    episode_root: Path,
    timeline: list[dict],
    captions: Path,
    output: Path,
    media: SingleClipMedia,
) -> list[str]:
    """Render one continuous source clip without mapping its original audio."""
    ffmpeg = toolchain()["ffmpeg"]
    total_ms = int(timeline[-1]["end_ms"]) - int(timeline[0]["start_ms"])
    total = total_ms / 1000
    clip = episode_root / media.file
    args = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{media.trim_start_ms / 1000:.3f}", "-t", f"{total:.3f}", "-i", str(clip)]
    filters: list[str] = [
        f"[0:v]scale={project.output.width}:{project.output.height}:force_original_aspect_ratio=increase,"
        f"crop={project.output.width}:{project.output.height},fps={project.output.fps},"
        f"trim=duration={total:.3f},setpts=PTS-STARTPTS[video]"
    ]
    audio_labels: list[str] = []
    for index, item in enumerate(timeline):
        duration_ms = int(item["end_ms"]) - int(item["start_ms"])
        narration_ms = int(item["narration_end_ms"]) - int(item["start_ms"])
        duration = duration_ms / 1000
        hold = max(0, (duration_ms - narration_ms) / 1000)
        audio = episode_root / item["audio"]
        args.extend(["-i", str(audio)])
        input_index = index + 1
        filters.append(f"[{input_index}:a]apad=pad_dur={hold:.3f},atrim=duration={duration:.3f},asetpts=PTS-STARTPTS[a{index}]")
        audio_labels.append(f"[a{index}]")
    filters.append("".join(audio_labels) + f"concat=n={len(timeline)}:v=0:a=1[narration]")
    audio_output = "[narration]"
    if project.render.bgm:
        bgm = (episode_root.parent.parent / project.render.bgm).resolve()
        args.extend(["-stream_loop", "-1", "-i", str(bgm)])
        bgm_input = len(timeline) + 1
        filters.append(f"[{bgm_input}:a]atrim=duration={total:.3f},volume={project.render.bgm_volume}[bgm]")
        filters.append("[narration][bgm]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95[audio]")
        audio_output = "[audio]"
    filters.append(f"[video]subtitles='{_subtitle_filter_path(captions)}':force_style='{subtitle_style(project)}'[videoout]")
    args.extend(["-filter_complex", ";".join(filters), "-map", "[videoout]", "-map", audio_output, "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-c:a", "aac", "-b:a", "192k", "-pix_fmt", "yuv420p", "-r", str(project.output.fps), "-movflags", "+faststart", str(output)])
    return args


def run_render(command: list[str], output: Path) -> None:
    output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(command, check=True)


def file_sha256(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def video_probe(path: Path, ffprobe: str) -> dict:
    result = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json", str(path)], capture_output=True, check=True, text=True)
    return json.loads(result.stdout)


def write_run_report(runs_root: Path, command: list[str], artifacts: dict, checks: dict) -> Path:
    runs_root.mkdir(parents=True, exist_ok=True)
    path = runs_root / "run-report.json"
    payload = {"created_at": datetime.now(UTC).isoformat(), "command": command, "artifacts": artifacts, "checks": checks}
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path
