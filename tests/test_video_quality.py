"""Clip quality settings: Fast stays quick; Best makes Wan 2.2 at the 720p it was trained for."""
import unittest
from unittest import mock

from tests import _env  # noqa: F401

from app import catalog, config
from app.engines.image import video_engine


def with_tae(installed: bool):
    """Pretend the tiny TAEHV decoder is (or isn't) downloaded."""
    real = config.DATA.__truediv__
    return mock.patch("app.engines.image.config.DATA", new=mock.MagicMock(
        __truediv__=lambda self, p: mock.MagicMock(exists=lambda: installed) if "taew" in str(p) else real(p)))


class Quality(unittest.TestCase):
    def test_fast_is_the_quick_size_with_the_tiny_decoder(self):
        with with_tae(True):
            s = video_engine.settings(catalog.get("vid-wan22-5b"), "fast")
        self.assertEqual((s["width"], s["height"], s["cfg"], s["flow_shift"]), (480, 832, 6.0, 3.0))
        self.assertTrue(s["tiny_decoder"])

    def test_best_wan22_is_native_720p_with_official_settings(self):
        with with_tae(True):
            s = video_engine.settings(catalog.get("vid-wan22-5b"), "best")
        self.assertEqual((s["width"], s["height"]), (704, 1280))      # Wan 2.2 TI2V-5B: "704*1280"
        self.assertEqual((s["cfg"], s["flow_shift"]), (5.0, 5.0))     # its official guide scale and shift
        self.assertTrue(s["tiny_decoder"])                           # 720p + tiny decoder beat 480p + full one

    def test_best_turbo_keeps_its_distilled_settings(self):
        with with_tae(True):
            s = video_engine.settings(catalog.get("vid-wan22-5b-turbo"), "best")
        self.assertEqual((s["width"], s["height"], s["cfg"], s["flow_shift"]), (704, 1280, 1.0, 5.0))

    def test_best_for_other_models_is_the_full_decoder(self):
        with with_tae(True):
            s = video_engine.settings(catalog.get("vid-wan21-1.3b"), "best")
        self.assertEqual((s["width"], s["height"]), (480, 832))
        self.assertFalse(s["tiny_decoder"])

    def test_sizes_are_valid_for_wan(self):
        for cid in ("vid-wan22-5b", "vid-wan22-5b-turbo"):
            for q in ("fast", "best"):
                s = video_engine.settings(catalog.get(cid), q)
                self.assertEqual(s["width"] % 32, 0)
                self.assertEqual(s["height"] % 32, 0)

    def test_studio_and_video_page_use_the_quality_size(self):
        with mock.patch.object(config, "load_settings", return_value={"video_quality": "best"}):
            self.assertEqual(video_engine.clip_size(catalog.get("vid-wan22-5b")), (704, 1280))
        with mock.patch.object(config, "load_settings", return_value={"video_quality": "fast"}):
            self.assertEqual(video_engine.clip_size(catalog.get("vid-wan22-5b")), (480, 832))


if __name__ == "__main__":
    unittest.main()
