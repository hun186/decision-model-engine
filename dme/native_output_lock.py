"""Local OS-backed exclusive lease for native benchmark output ownership."""
from __future__ import annotations

from contextlib import contextmanager
import os
from pathlib import Path

LOCK_NAME=".native-writer.lock"
_MAGIC=b"D"


def _lock(fp):
    fp.seek(0)
    if os.name=="nt":
        import msvcrt
        msvcrt.locking(fp.fileno(),msvcrt.LK_NBLCK,1)
    elif os.name=="posix":
        import fcntl
        fcntl.flock(fp.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
    else:
        raise OSError("unsupported output lock platform")


def _unlock(fp):
    fp.seek(0)
    if os.name=="nt":
        import msvcrt
        msvcrt.locking(fp.fileno(),msvcrt.LK_UNLCK,1)
    else:
        import fcntl
        fcntl.flock(fp.fileno(),fcntl.LOCK_UN)


@contextmanager
def output_lease(directory,*,create=False):
    """Keep a persistent marker; OS releases the lock when the owner exits.

    The directory must be on a local filesystem supporting the relevant lock.
    Do not delete the marker while a run is active. This is cooperative local
    ownership, not a distributed lock or proof of remote request cancellation.
    """
    path=Path(directory)/LOCK_NAME
    if path.is_symlink():
        raise ValueError("invalid output lock marker")
    with path.open("x+b" if create else "r+b") as fp:
        if create:
            fp.write(_MAGIC)
            fp.flush()
        try:
            _lock(fp)
        except OSError as exc:
            raise ValueError("output writer lease unavailable") from exc
        try:
            fp.seek(0)
            if fp.read(2)!=_MAGIC:
                raise ValueError("invalid output lock marker")
            yield
        finally:
            _unlock(fp)
