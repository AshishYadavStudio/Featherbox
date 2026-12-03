"""Smooth AI clips: RIFE frame interpolation, the graphics card it runs on, and the fallback to FFmpeg."""
import unittest
import zipfile
from pathlib import Path
from unittest import mock

from tests import _env  # noqa: F401

from app import catalog, config
from app.downloads import wanted_members
from app.engines import interp


class PickGPU(unittest.TestCase):
    def test_dedicated_card_over_built_in_graphics(self):
        laptop = {0: "AMD Radeon(TM) Graphics", 1: "NVIDIA GeForce RTX 3050 Laptop GPU"}
        self.assertEqual(interp.pick_gpu(laptop), 1)
        self.assertEqual(interp.pick_gpu({0: "Intel(R) UHD Graphics", 1: "AMD Radeon RX 7600"}), 1)
        self.assertEqual(interp.pick_gpu({0: "Intel(R) Iris(R) Xe Graphics", 1: "Intel(R) Arc(TM) A750"}), 1)

    def test_built_in_graphics_alone(self):
        self.assertEqual(interp.pick_gpu({0: "AMD Radeon 860M"}), 0)

    def test_no_vulkan_device(self):
        self.assertIsNone(interp.pick_gpu({}))


class Frames(unittest.TestCase):
    def test_frame_count(self):
        self.assertEqual(interp.frame_count(33, 16, 30), 62)      # Wan: 33 frames at 16 fps, about 2 s
        self.assertEqual(interp.frame_count(1, 16, 30), 2)

    def test_falls_back_to_ffmpeg(self):
        with mock.patch.object(interp, "rife_frames", return_value=None):
            args, vf = interp.smooth_input(Path("clip.avi"), Path("work"), 30)
        self.assertEqual(args, ["-i", "clip.avi"])
        self.assertTrue(vf.startswith("minterpolate=fps=30"))

    def test_uses_rife_frames(self):
        with mock.patch.object(interp, "rife_frames", return_value=Path("work/out")):
            args, vf = interp.smooth_input(Path("clip.avi"), Path("work"), 30)
        self.assertEqual(vf, "")
        self.assertIn("-framerate", args)
        self.assertTrue(args[-1].endswith("%08d.png"))

    def test_not_installed(self):
        with mock.patch.object(interp, "rife_exe", return_value=None):
            self.assertIsNone(interp.rife_frames(Path("clip.avi"), Path("work"), 30))


class Catalog(unittest.TestCase):
    def test_rife_entry(self):
        r = catalog.get("rife")
        self.assertEqual(r.kind, "engine")
        self.assertEqual(r.files[0].extract_to, f"bin/{catalog.RIFE_DIR}")
        self.assertIn("rife-v4", catalog.RIFE_DIR)     # the program reads the model version from the folder name
        self.assertIn(f"*/{catalog.RIFE_DIR}/*", r.files[0].members)
        self.assertIn("rife-ncnn-vulkan" + config.EXE, r.files[0].members)

    def test_offered_to_pcs_with_a_video_model(self):
        hw = {"backend": "cuda", "vram_mb": 4096, "ram_gb": 32}
        with mock.patch.object(catalog, "installed", return_value=[]):
            self.assertNotIn("rife", catalog.recommended_set(hw))
        with mock.patch.object(catalog, "installed", return_value=[catalog.get("vid-wan22-5b")]):
            self.assertIn("rife", catalog.recommended_set(hw))


class ZipMembers(unittest.TestCase):
    def test_only_the_one_model_folder(self):
        """Every RIFE model folder has a flownet.bin: a path pattern picks just the v4.6 one."""
        names = ["rife/rife.exe", "rife/LICENSE", "rife/rife-v4/flownet.bin", "rife/rife-v4.6/flownet.bin",
                 "rife/rife-v4.6/flownet.param", "rife/rife-UHD/flownet.bin", "rife/rife-v4.6/"]
        infos = [zipfile.ZipInfo(n) for n in names]
        got = [i.filename for i in wanted_members(infos, ("rife.exe", "LICENSE", "*/rife-v4.6/*"))]
        self.assertEqual(got, ["rife/rife.exe", "rife/LICENSE", "rife/rife-v4.6/flownet.bin",
                               "rife/rife-v4.6/flownet.param"])

    def test_plain_names_still_work(self):
        infos = [zipfile.ZipInfo(n) for n in ("bin/whisper.dll", "bin/ggml-cpu-haswell.dll", "bin/other.dll")]
        got = [i.filename for i in wanted_members(infos, ("whisper.dll", "ggml-cpu-*"))]
        self.assertEqual(got, ["bin/whisper.dll", "bin/ggml-cpu-haswell.dll"])


if __name__ == "__main__":
    unittest.main()
