"""One heavy job at a time (Chatterbox, Blender, the final export): a file lock shared by every process on the machine.
A job that finds the lock taken WAITS (queues); it does not fail. Lock file: $EXPOSIT_DATA/heavy.lock. The lock is released
by the OS if the process dies, so a crash never leaves it stuck. Off unless EXPOSIT_HEAVY_LOCK=1 (the Docker image sets it),
so a Windows laptop behaves exactly as before."""
from __future__ import annotations
import contextlib, os, time
from pathlib import Path


def enabled() -> bool:
    return os.environ.get("EXPOSIT_HEAVY_LOCK", "0") == "1"


@contextlib.contextmanager
def heavy(name: str = "job", log=print):
    if not enabled():
        yield
        return
    from . import config
    path = Path(config.DATA) / "heavy.lock"
    path.parent.mkdir(parents=True, exist_ok=True)
    f = open(path, "a+b")
    waited = False
    t0 = time.time()
    try:
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if not waited:
                    log(f"heavy lock: another heavy job is running; {name} is queued"); waited = True
                time.sleep(2)
        if waited:
            log(f"heavy lock: {name} starts after {time.time() - t0:.0f} s in the queue")
        f.seek(0); f.truncate(); f.write(f"{name} pid {os.getpid()}\n".encode()); f.flush()
        yield
    finally:
        try:
            if os.name == "nt":
                import msvcrt
                f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)
        except OSError:
            pass
        f.close()
