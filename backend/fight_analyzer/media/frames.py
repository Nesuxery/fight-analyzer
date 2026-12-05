"""Small still frames of the analysis copy for the key moments of the judging tab (v2 Bölüm 5.5).

jobs/<id>/frames/<video key>-<frame>.jpg, 320 px wide, made on the first request and reused
afterwards. A new analysis copy (another key) starts the folder afresh; at most `KEEP` files
stay (the oldest go). Kept apart from the history thumbnail (thumbnail.py), which removes its
own older files.
"""

from __future__ import annotations

from pathlib import Path

import cv2

from fight_analyzer.fsutil import write_bytes_atomic

WIDTH = 320
QUALITY = 80
KEEP = 200
FOLDER = "frames"


def frame_path(job_dir: Path, video_key: str, frame: int) -> Path:
    return job_dir / FOLDER / f"{video_key[:16]}-{frame}.jpg"


def _read(video: Path, frame: int):
    cap = cv2.VideoCapture(str(video))
    try:
        cap.set(cv2.CAP_PROP_POS_FRAMES, frame)
        ok, image = cap.read()
    finally:
        cap.release()
    return image if ok else None


def _remove(f: Path) -> None:
    """Best effort: on Windows a file another request is sending cannot be removed now (next time)."""
    try:
        f.unlink(missing_ok=True)
    except OSError:
        pass


def _mtime(f: Path) -> float | None:
    try:
        return f.stat().st_mtime
    except OSError:
        return None


def _tidy(folder: Path, video_key: str, keep: Path) -> None:
    """Remove the frames of an older analysis copy, and the oldest beyond KEEP."""
    prefix = f"{video_key[:16]}-"
    files = [f for f in folder.glob("*.jpg") if f != keep]
    for f in files:
        if not f.name.startswith(prefix):
            _remove(f)
    dated = [(t, f) for f in files if f.name.startswith(prefix) and (t := _mtime(f)) is not None]
    mine = [f for _, f in sorted(dated)]
    for f in mine[: max(0, len(mine) + 1 - KEEP)]:
        _remove(f)


def ensure_frame(job_dir: Path, video: Path, video_key: str, frame: int) -> Path | None:
    """Path of the JPEG of `frame` (written when missing); None when it cannot be decoded."""
    path = frame_path(job_dir, video_key, frame)
    if path.is_file():
        return path
    image = _read(video, frame)
    if image is None:
        return None
    h, w = image.shape[:2]
    if w > WIDTH:
        image = cv2.resize(image, (WIDTH, max(1, round(h * WIDTH / w))), interpolation=cv2.INTER_AREA)
    ok, buf = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, QUALITY])
    if not ok:
        return None
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        write_bytes_atomic(path, buf.tobytes())
    except OSError:
        # two requests for the same frame: the other one's file is in place (and may be in use)
        return path if path.is_file() else None
    _tidy(path.parent, video_key, path)
    return path
