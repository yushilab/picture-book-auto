from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from video_studio.captions import write_captions
from video_studio.models import SubtitleSettings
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


if __name__ == "__main__":
    unittest.main()
