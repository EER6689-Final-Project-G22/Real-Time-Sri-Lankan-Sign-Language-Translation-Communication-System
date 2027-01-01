"""Sign videos for the Sinhala -> SLSL direction.

Only real dataset clips are used. `prepare_videos()` copies one clip per approved
concept from the dataset into data/sign_videos/ and converts it to H.264 MP4, the
format every browser can play (.mov / mp4v files often do not play in Chrome).
`video_url()` returns a URL only when the file really exists - the app never
shows a video that is not there.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from urllib.parse import quote

from ..config import settings


def video_path(concept: dict) -> Path:
    return settings.sign_video_dir / concept["video"]


def video_url(concept: dict | None) -> str | None:
    if concept and video_path(concept).is_file():
        return "/videos/" + quote(concept["video"])
    return None


def _ffmpeg() -> str | None:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return shutil.which("ffmpeg")


def convert_to_web_mp4(src: Path, dst: Path) -> bool:
    """Re-encode to H.264/yuv420p MP4 (plays in all browsers). Falls back to a
    plain copy when ffmpeg is unavailable and the source is already .mp4."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    exe = _ffmpeg()
    if exe:
        cmd = [exe, "-y", "-loglevel", "error", "-i", str(src), "-an",
               "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast",
               "-crf", "26", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2",
               "-movflags", "+faststart", str(dst)]
        if subprocess.run(cmd).returncode == 0:
            return True
    if src.suffix.lower() == ".mp4":
        shutil.copyfile(src, dst)
        return True
    return False


def prepare_videos(knowledge_base: dict, find_videos) -> dict[str, str]:
    """find_videos(concept_id) -> list of dataset video paths for that sign."""
    status = {}
    for cid, c in knowledge_base.items():
        dst = video_path(c)
        if dst.is_file():
            status[cid] = "exists"
            continue
        videos = find_videos(cid)
        if not videos:
            status[cid] = "missing in dataset"
            continue
        status[cid] = "copied" if convert_to_web_mp4(videos[0], dst) else "conversion failed"
    return status
