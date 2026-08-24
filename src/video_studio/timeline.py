from __future__ import annotations

import json
import subprocess
from pathlib import Path

from .models import EpisodeManifest, VoiceSettings


def timestamp(milliseconds: int) -> str:
    hours, remainder = divmod(milliseconds, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    seconds, millis = divmod(remainder, 1_000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{millis:03}"


def audio_duration_ms(path: Path, ffprobe: str) -> int:
    result = subprocess.run([ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)], capture_output=True, check=True, text=True)
    return round(float(result.stdout.strip()) * 1000)


def build_timeline(episode: EpisodeManifest, episode_root: Path, voice: VoiceSettings, ffprobe: str) -> list[dict]:
    current_ms = 0
    timeline: list[dict] = []
    for shot in episode.shots:
        audio_path = episode_root / "audio" / f"{shot.id}.{voice.codec}"
        if not audio_path.exists():
            raise FileNotFoundError(f"Missing audio for shot {shot.id}: {audio_path}")
        narration_ms = audio_duration_ms(audio_path, ffprobe)
        end_ms = current_ms + narration_ms + shot.min_hold_ms
        timeline.append({"id": shot.id, "start_ms": current_ms, "narration_end_ms": current_ms + narration_ms, "end_ms": end_ms, "audio": str(audio_path.relative_to(episode_root)).replace("\\", "/"), "image": shot.image, "narration": shot.narration, "subtitle": shot.subtitle or shot.narration})
        current_ms = end_ms
    return timeline


def write_timeline(timeline: list[dict], runs_root: Path) -> Path:
    runs_root.mkdir(parents=True, exist_ok=True)
    path = runs_root / "timeline.json"
    path.write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
    return path
