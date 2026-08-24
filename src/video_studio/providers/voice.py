from __future__ import annotations

from pathlib import Path
from typing import Protocol

from ..models import Shot, VoiceSettings
from .tencent import TencentVoiceProvider


class VoiceProvider(Protocol):
    """Provider boundary: the pipeline only needs one audio file per shot."""

    name: str

    def synthesize(self, voice: VoiceSettings, shot: Shot, destination: Path) -> None: ...


def resolve_voice_provider(name: str) -> VoiceProvider:
    if name == "tencent":
        return TencentVoiceProvider()
    raise ValueError(f"Unsupported voice provider: {name}. Install or implement an adapter first.")
