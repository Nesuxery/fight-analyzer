"""Publishing a file or a folder while another program has it open. Windows refuses such a rename
(PermissionError, WinError 5), so there these tests meet a real lock; other systems just rename."""

from __future__ import annotations

import os
import threading
import time
from pathlib import Path
from typing import BinaryIO

import pytest

from fight_analyzer import fsutil
from fight_analyzer.fsutil import staging_dir, write_bytes_atomic, write_json_atomic


def read_for(path: Path, seconds: float) -> BinaryIO:
    """Open `path` like another program that reads it, and let go after `seconds`."""
    reader = open(path, "rb")
    threading.Timer(seconds, reader.close).start()
    return reader


@pytest.mark.parametrize("write, data", [(write_json_atomic, "new"), (write_bytes_atomic, b"new")])
def test_a_short_lock_only_delays_the_write(tmp_path: Path, write, data):
    path = tmp_path / "preview.json"
    path.write_bytes(b"old")
    reader = read_for(path, 0.3)
    write(path, data)
    assert path.read_bytes() == b"new"
    assert os.name != "nt" or reader.closed  # it really waited for the reader
    assert os.listdir(tmp_path) == ["preview.json"]


def test_a_lasting_lock_is_raised_in_the_end(tmp_path: Path, monkeypatch):
    path = tmp_path / "preview.json"
    path.write_bytes(b"old")
    tries = []

    def refuse(src, dst):
        tries.append(dst)
        raise PermissionError(13, "in use", str(dst))

    monkeypatch.setattr(fsutil, "REPLACE_WAIT_S", 0.2)
    monkeypatch.setattr(os, "replace", refuse)
    with pytest.raises(PermissionError):
        write_json_atomic(path, "new")
    assert len(tries) > 1
    assert path.read_bytes() == b"old" and os.listdir(tmp_path) == ["preview.json"]


def test_a_staged_result_survives_a_short_lock(tmp_path: Path):
    final = tmp_path / "pose" / "key"
    with staging_dir(final) as stage:
        (stage / "keypoints.npy").write_bytes(b"hours of work")
        scanner = read_for(stage / "keypoints.npy", 0.3)  # e.g. a virus scanner looking at the new file
    assert (final / "keypoints.npy").read_bytes() == b"hours of work"
    assert os.name != "nt" or scanner.closed
    assert os.listdir(final.parent) == ["key"]


def test_an_entry_published_by_another_writer_is_kept_without_waiting(tmp_path: Path, monkeypatch):
    final = tmp_path / "pose" / "key"
    final.mkdir(parents=True)
    (final / "a.npy").write_bytes(b"first")
    monkeypatch.setattr(time, "sleep", lambda s: pytest.fail("waited for a folder that is already there"))
    with staging_dir(final) as stage:
        (stage / "a.npy").write_bytes(b"second")
    assert (final / "a.npy").read_bytes() == b"first" and os.listdir(final.parent) == ["key"]
