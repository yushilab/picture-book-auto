from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, PositiveInt, field_validator, model_validator


class OutputSettings(BaseModel):
    width: PositiveInt = 1080
    height: PositiveInt = 1920
    aspect_ratio: str = "9:16"
    fps: PositiveInt = 30


class SubtitleSettings(BaseModel):
    font_name: str = "Microsoft YaHei"
    font_size: float = Field(default=8, gt=0)
    bold: bool = True
    primary_ass_color: str = "&H00FFFFFF"
    outline_ass_color: str = "&H00202020"
    outline_width: float = Field(default=1.0, ge=0)
    shadow: float = Field(default=0, ge=0)
    alignment: int = Field(default=2, ge=1, le=9)
    margin_left: int = Field(default=72, ge=0)
    margin_right: int = Field(default=72, ge=0)
    margin_v: int = Field(default=48, ge=0)
    max_caption_lines: int = Field(default=2, ge=1, le=4)
    caption_strategy: Literal["full_narration", "split_by_punctuation"] = "split_by_punctuation"


class RenderSettings(BaseModel):
    transition_duration_ms: int = Field(default=300, ge=0, le=2_000)
    zoom_rate: float = Field(default=0.00025, ge=0, le=0.01)
    zoom_max: float = Field(default=1.055, ge=1.0, le=1.2)
    bgm: str | None = None
    bgm_volume: float = Field(default=0.08, ge=0, le=1)


class VoiceSettings(BaseModel):
    provider: str = "tencent"
    voice_type: PositiveInt | None = None
    codec: Literal["wav", "mp3", "pcm"] = "wav"
    sample_rate: int = 24000
    speed: float = -1.0
    volume: float = 0.0
    emotion_category: str | None = "peaceful"
    emotion_intensity: int = Field(default=120, ge=50, le=200)


class ProjectConfig(BaseModel):
    schema_version: Literal[1] = 1
    name: str = Field(min_length=1)
    content_template: Literal["children-story", "classic-commentary", "single-clip-narration"]
    output: OutputSettings = Field(default_factory=OutputSettings)
    voice: VoiceSettings = Field(default_factory=VoiceSettings)
    subtitles: SubtitleSettings = Field(default_factory=SubtitleSettings)
    render: RenderSettings = Field(default_factory=RenderSettings)
    visual_style: dict[str, Any] = Field(default_factory=dict)
    publishing: dict[str, Any] = Field(default_factory=dict)


class PublishingPackage(BaseModel):
    platform_title: str = Field(min_length=1, max_length=80)
    description: str = Field(min_length=1, max_length=1_000)
    cover_image: str = Field(min_length=1)
    cover_headline: str = Field(min_length=1, max_length=30)


class ClipAttribution(BaseModel):
    url: str = Field(min_length=1)
    platform: str = Field(min_length=1)
    author: str = Field(min_length=1)
    license: str = Field(min_length=1)
    retrieved_at: str = Field(min_length=1)


class SingleClipMedia(BaseModel):
    type: Literal["single_clip"]
    file: str = Field(min_length=1)
    original_audio: Literal["mute"] = "mute"
    trim_start_ms: int = Field(default=0, ge=0)
    trim_end_ms: int = Field(gt=0)
    source: ClipAttribution

    @model_validator(mode="after")
    def selected_range_is_valid(self) -> "SingleClipMedia":
        if self.trim_end_ms <= self.trim_start_ms:
            raise ValueError("media.trim_end_ms must be greater than media.trim_start_ms")
        return self

    @property
    def duration_ms(self) -> int:
        return self.trim_end_ms - self.trim_start_ms


class Shot(BaseModel):
    id: str
    narration: str = Field(min_length=1)
    subtitle: str | None = None
    image: str | None = None
    visual_focus: str = Field(min_length=1)
    animation: str = Field(min_length=1)
    min_hold_ms: int = Field(default=600, ge=0, le=10_000)
    emotion_category: str | None = None
    emotion_intensity: int | None = Field(default=None, ge=50, le=200)


class EpisodeManifest(BaseModel):
    schema_version: Literal[1] = 1
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    title: str = Field(min_length=1)
    template: Literal["children-story", "classic-commentary", "single-clip-narration"]
    source: dict[str, Any] = Field(default_factory=dict)
    media: SingleClipMedia | None = None
    publishing: PublishingPackage
    shots: list[Shot] = Field(min_length=1)

    @field_validator("shots")
    @classmethod
    def sequential_shot_ids(cls, shots: list[Shot]) -> list[Shot]:
        expected = [f"{number:02d}" for number in range(1, len(shots) + 1)]
        actual = [shot.id for shot in shots]
        if actual != expected:
            raise ValueError(f"shot ids must be sequential: expected {expected}, got {actual}")
        return shots

    @model_validator(mode="after")
    def media_matches_template(self) -> "EpisodeManifest":
        if self.template == "single-clip-narration":
            if self.media is None:
                raise ValueError("single-clip-narration requires a media block")
        elif self.media is not None:
            raise ValueError("media is only supported by the single-clip-narration template")
        elif any(shot.image is None for shot in self.shots):
            raise ValueError("image-based templates require image for every shot")
        return self


class Brief(BaseModel):
    schema_version: Literal[1] = 1
    template: Literal["children-story", "classic-commentary", "single-clip-narration"]
    topic: str = Field(min_length=1)
    audience: str = Field(min_length=1)
    source: dict[str, Any] = Field(default_factory=dict)
    review_checklist: list[str] = Field(default_factory=list)
