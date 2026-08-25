from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from video_studio.captions import write_captions
from video_studio.media import build_single_clip_render_command
from video_studio.models import ProjectConfig, SingleClipMedia, SubtitleSettings
from video_studio.project import initialise_project, load_episode, load_project


class VideoStudioTests(unittest.TestCase):
    def test_bundled_templates_initialise_and_validate(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = initialise_project("classic-commentary", Path(temporary) / "classics", "测试栏目")
            project = load_project(root / "series.yaml")
            episode = load_episode(root / "episodes" / "001-first-video" / "episode.yaml")
            review = (root / "episodes" / "001-first-video" / "state" / "review.yaml").read_text(encoding="utf-8")
        self.assertEqual(project.content_template, "classic-commentary")
        self.assertEqual(episode.template, "classic-commentary")
        self.assertEqual(episode.shots[0].id, "01")
        self.assertIn("script_approved: false", review)

    def test_caption_segments_fill_the_audio_window(self) -> None:
        timeline = [{"start_ms": 0, "narration_end_ms": 2000, "subtitle": "第一句。第二句！"}]
        with tempfile.TemporaryDirectory() as temporary:
            target = write_captions(timeline, SubtitleSettings(), Path(temporary) / "captions.srt")
            text = target.read_text(encoding="utf-8-sig")
        self.assertIn("00:00:00,000 -->", text)
        self.assertIn("00:00:02,000", text)
        self.assertIn("第一句。", text)
        self.assertIn("第二句！", text)

    def test_single_clip_template_initialises_without_storyboard_images(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = initialise_project("single-clip-narration", Path(temporary) / "clip", "测试视频")
            project = load_project(root / "series.yaml")
            episode = load_episode(root / "episodes" / "001-first-video" / "episode.yaml")
        self.assertEqual(project.content_template, "single-clip-narration")
        self.assertIsNotNone(episode.media)
        self.assertEqual(episode.media.original_audio, "mute")
        self.assertIsNone(episode.shots[0].image)

    def test_single_clip_renderer_never_maps_the_source_audio(self) -> None:
        project = ProjectConfig(name="测试视频", content_template="single-clip-narration")
        media = SingleClipMedia.model_validate(
            {
                "type": "single_clip",
                "file": "assets/clips/source.mp4",
                "trim_end_ms": 5000,
                "source": {"url": "https://example.com", "platform": "Example", "author": "Author", "license": "License", "retrieved_at": "2026-08-25"},
            }
        )
        timeline = [{"id": "01", "start_ms": 0, "narration_end_ms": 4000, "end_ms": 4500, "audio": "audio/01.wav", "subtitle": "测试"}]
        with patch("video_studio.media.toolchain", return_value={"ffmpeg": "ffmpeg", "ffprobe": "ffprobe"}):
            command = build_single_clip_render_command(project, Path("episode"), timeline, Path("episode/runs/captions.srt"), Path("episode/output/test.mp4"), media)
        self.assertIn("[0:v]", " ".join(command))
        self.assertNotIn("0:a", command)
        self.assertIn("[narration]", command)


if __name__ == "__main__":
    unittest.main()
