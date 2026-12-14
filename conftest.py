import atexit
import os
import tempfile
from pathlib import Path

# Use an isolated per-process temp SQLite file (WAL-capable for true async concurrency)
_TEST_DB_PATH = Path(tempfile.gettempdir()) / f"prohori_pytest_{os.getpid()}.db"
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_TEST_DB_PATH.as_posix()}"
# Enable explicit demo mode for functional tests unless a specific security test unsets it
os.environ.setdefault("DEMO_MODE", "true")


def _cleanup_test_db() -> None:
    for suffix in ("", "-wal", "-shm"):
        p = Path(f"{_TEST_DB_PATH}{suffix}")
        try:
            if p.exists():
                p.unlink()
        except OSError:
            pass


atexit.register(_cleanup_test_db)

