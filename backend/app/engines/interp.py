"""Frame interpolation for AI clips: the video model paints 16 frames a second; the video needs 30.

RIFE (a small AI model, run with ncnn on Vulkan, so on any graphics card) fills in the frames in between.
FFmpeg's minterpolate, used when RIFE isn't installed or there's no Vulkan graphics card, guesses them by
blending blocks of pixels, which leaves square artefacts on fast motion such as water.
"""
from __future__ import annotations

import logging
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

from .. import catalog, config

log = logging.getLogger(__name__)

_DEVICE = re.compile(r"^\[(\d+) ([^\]]+)\]", re.M)
_FPS = re.compile(r"(\d+(?:\.\d+)?) fps")
_gpu_cache: dict[str, int | None] = {}


def rife_exe() -> Path | None:
    """The RIFE program, if it and its model are installed."""
    exe = catalog.find_exe(catalog.RIFE_DIR, (catalog.exe_name("rife-ncnn-vulkan"),))
    return exe if exe and (exe.parent / "flownet.bin").exists() else None


def pick_gpu(devices: dict[int, str]) -> int | None:
    """The Vulkan device to use: a dedicated card over built-in graphics; None if there is none at all."""
    if not devices:
        return None
    for want in ("nvidia", "radeon rx", "radeon pro", "arc"):
        for i, name in sorted(devices.items()):
            if want in name.lower():
                return i
    return min(devices)


def _gpu(exe: Path) -> int | None:
    """Ask RIFE which graphics devices it sees (it lists them on every run), once per app start."""
    key = str(exe)
    if key not in _gpu_cache:
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            (t / "i").mkdir()
            (t / "o").mkdir()
            for k in (1, 2):
                Image.new("RGB", (64, 64), (k * 60, 0, 0)).save(t / "i" / f"{k:08d}.png")
            try:
                r = subprocess.run([str(exe), "-i", str(t / "i"), "-o", str(t / "o"), "-m", str(exe.parent),
                                    "-n", "3"], capture_output=True, text=True, encoding="utf-8", errors="replace",
                                   timeout=60, cwd=exe.parent, creationflags=config.NO_WINDOW)
                devices = {int(i): name.strip() for i, name in _DEVICE.findall(r.stderr + r.stdout)}
            except (OSError, subprocess.SubprocessError):
                devices = {}
        _gpu_cache[key] = pick_gpu(devices)
        log.info("RIFE devices %s, using %s", devices, _gpu_cache[key])
    return _gpu_cache[key]


def frame_count(n_in: int, fps_in: float, fps_out: int) -> int:
    """How many frames the same clip has at `fps_out`."""
    return max(2, round(n_in * fps_out / fps_in))


def _fps(path: Path) -> float | None:
    r = subprocess.run([catalog.ffmpeg_exe(), "-hide_banner", "-i", str(path)], capture_output=True, text=True,
                       encoding="utf-8", errors="replace", creationflags=config.NO_WINDOW)
    m = _FPS.search(r.stderr)
    return float(m.group(1)) if m else None


def rife_frames(raw: Path, work: Path, fps_out: int) -> Path | None:
    """`raw`'s frames filled in to `fps_out` with RIFE, as work/out/00000001.png...; None when RIFE can't run
    here (not installed, no Vulkan graphics card, or it failed): the caller then uses FFmpeg instead."""
    exe = rife_exe()
    if exe is None:
        return None
    gpu = _gpu(exe)
    fps_in = _fps(raw)
    if gpu is None or not fps_in:
        return None
    src, dst = work / "in", work / "out"
    shutil.rmtree(work, ignore_errors=True)
    src.mkdir(parents=True)
    dst.mkdir()
    try:
        subprocess.run([catalog.ffmpeg_exe(), "-y", "-hide_banner", "-loglevel", "error", "-i", str(raw),
                        str(src / "%08d.png")], check=True, capture_output=True, creationflags=config.NO_WINDOW)
        n_out = frame_count(len(list(src.glob("*.png"))), fps_in, fps_out)
        r = subprocess.run([str(exe), "-i", str(src), "-o", str(dst), "-m", str(exe.parent), "-n", str(n_out),
                            "-g", str(gpu)], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=600, cwd=exe.parent, creationflags=config.NO_WINDOW)
    except (OSError, subprocess.SubprocessError) as e:
        log.warning("RIFE failed, using FFmpeg instead: %s", e)
        return None
    got = len(list(dst.glob("*.png")))
    if r.returncode != 0 or got != n_out:
        log.warning("RIFE failed (exit %s, %s of %s frames), using FFmpeg instead: %s",
                    r.returncode, got, n_out, (r.stderr or "").strip()[-300:])
        return None
    return dst


def smooth_input(raw: Path, work: Path, fps_out: int) -> tuple[list[str], str]:
    """FFmpeg input arguments and the start of a filter chain that give `raw` at `fps_out` frames a second."""
    frames = rife_frames(raw, work, fps_out)
    if frames is not None:
        return ["-framerate", str(fps_out), "-start_number", "1", "-i", str(frames / "%08d.png")], ""
    return ["-i", str(raw)], f"minterpolate=fps={fps_out}:mi_mode=mci:mc_mode=aobmc:vsbmc=1,"
