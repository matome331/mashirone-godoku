"""Run with python -m unittest scripts.test_source_conflicts."""
import json
import tempfile
import unittest
from pathlib import Path

from scripts.sync_txt_to_db import source_conflicts


class VideoSourceTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        archive = self.root / "mimy_archive_all"
        archive.mkdir()
        records = [
            dict(video_id="A", text="2:01:25 やすり（砥石）"),
            dict(video_id="B", text="2:01:25 おせち（お歳暮）（補足）"),
        ]
        (archive / "_all_comments.json").write_text(json.dumps(records), encoding="utf8")
        queue = self.root / "review_comments"
        queue.mkdir()
        review = dict(video_id="C", comments=[dict(text="1:05 ゆうび（夕陽）あらの（荒野）")])
        (queue / "C.json").write_text(json.dumps(review), encoding="utf8")

    def check_source(self, video, ts="2:01:25", reading="おせち", original="お歳暮"):
        row = dict(video_id=video, timestamp=ts, reading=reading, original=original)
        return list(source_conflicts([row], self.root))

    def test_wrong_video_same_second(self):
        self.assertIn("元コメント: B", self.check_source("A")[0])
        self.assertFalse(self.check_source("B"))
        self.assertFalse(self.check_source("A", "2:01:25", "やすり", "砥石"))

    def test_manual_and_repeat(self):
        self.assertFalse(self.check_source("A", "2:01:26"))
        self.assertFalse(self.check_source("A", "2:01:25", "にふつ", "煮沸"))

    def test_multiple_pairs_and_equivalent_time(self):
        for reading, original in [("ゆうび", "夕陽"), ("あらの", "荒野")]:
            self.assertTrue(self.check_source("A", "0:01:05", reading, original))
            self.assertFalse(self.check_source("C", "0:01:05", reading, original))
