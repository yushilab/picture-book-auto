from __future__ import annotations

from importlib import resources
from pathlib import Path

import yaml

from .models import Brief, EpisodeManifest, ProjectConfig


def read_yaml(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def load_project(path: Path) -> ProjectConfig:
    return ProjectConfig.model_validate(read_yaml(path))


def load_episode(path: Path) -> EpisodeManifest:
    return EpisodeManifest.model_validate(read_yaml(path))


def load_brief(path: Path) -> Brief:
    return Brief.model_validate(read_yaml(path))


def project_root_for_episode(episode_path: Path) -> Path:
    candidate = episode_path.resolve().parent
    while candidate != candidate.parent:
        if (candidate / "series.yaml").exists():
            return candidate
        candidate = candidate.parent
    raise FileNotFoundError("Could not find series.yaml above the episode manifest.")


def initialise_project(template: str, destination: Path, name: str) -> Path:
    if template not in {"children-story", "classic-commentary", "single-clip-narration"}:
        raise ValueError(f"Unsupported template: {template}")
    destination = destination.resolve()
    if destination.exists() and any(destination.iterdir()):
        raise ValueError(f"Destination is not empty: {destination}")
    destination.mkdir(parents=True, exist_ok=True)
    episode_root = destination / "episodes" / "001-first-video"
    episode_root.mkdir(parents=True, exist_ok=True)
    template_root = resources.files("video_studio").joinpath("templates", template)
    for item in template_root.iterdir():
        target_root = destination if item.name == "series.yaml" else episode_root
        target = target_root / item.name.replace(".example", "")
        target.write_text(item.read_text(encoding="utf-8").replace("__PROJECT_NAME__", name), encoding="utf-8")
    for directory in (episode_root / "assets" / "images", episode_root / "assets" / "clips", episode_root / "assets" / "cover", episode_root / "audio", episode_root / "runs", episode_root / "output", episode_root / "state"):
        directory.mkdir(parents=True, exist_ok=True)
    (episode_root / "state" / "review.yaml").write_text(
        "phase: script_review\nscript_approved: false\nassets_approved: false\nfinal_approved: false\n",
        encoding="utf-8",
    )
    return destination
