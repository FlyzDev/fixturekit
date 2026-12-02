"""Internal bounded local-file input for the public file entry points."""
import os
import stat
from pathlib import Path


def read_bounded_file(path, limit):
    """Reject special files and final symlinks before a bounded read."""
    path = Path(path)
    if not stat.S_ISREG(path.lstat().st_mode):
        raise ValueError("expected a regular input file")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    # Reduce final-component replacement races where supported. This
    # does not isolate parent paths or concurrent filesystem changes.
    flags |= getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(path, flags)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("expected a regular input file")
        if info.st_size > limit:
            raise ValueError("input exceeds size limit")
        with os.fdopen(fd, "rb", closefd=False) as handle:
            raw = handle.read(limit + 1)
        if len(raw) > limit:
            raise ValueError("input exceeds size limit")
        return raw
    finally:
        os.close(fd)
