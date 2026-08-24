from __future__ import annotations

import re
from pathlib import Path

from .models import SubtitleSettings
from .timeline import timestamp


def _segments(text: str, strategy: str) -> list[str]:
    if strategy == "full_narration":
        return [text]
    return [part.strip() for part in re.split(r"(?<=[。！？；…])", text) if part.strip()]


def write_captions(timeline: list[dict], settings: SubtitleSettings, destination: Path) -> Path:
    lines: list[str] = []
    index = 1
    for shot in timeline:
        pieces = _segments(shot["subtitle"], settings.caption_strategy)
        total_weight = sum(max(len(piece), 1) for piece in pieces)
        start = int(shot["start_ms"])
        narration_end = int(shot["narration_end_ms"])
        duration = narration_end - start
        elapsed = 0
        for piece_index, piece in enumerate(pieces):
            if piece_index == len(pieces) - 1:
                end = narration_end
            else:
                elapsed += round(duration * len(piece) / total_weight)
                end = start + elapsed
            lines.extend((str(index), f"{timestamp(start)} --> {timestamp(end)}", piece, ""))
            index += 1
            start = end
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text("\n".join(lines), encoding="utf-8-sig")
    return destination
