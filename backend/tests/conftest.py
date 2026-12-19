"""Test settings, applied before any test module imports the app.

`app.database` builds its engine at import time from the cached settings, so
the database URL must be set before the first test module touches `app`. The
tests that need a database get a throwaway SQLite file; the rest never connect.
"""
import os
import tempfile
from pathlib import Path

_DB = Path(tempfile.mkdtemp()) / "unioptt-test.db"
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{_DB}"
os.environ["UNIOPTT_TEST_DB"] = str(_DB)
os.environ.setdefault("ADMIN_SECRET", "test-secret")
os.environ.setdefault("ENVIRONMENT", "test")
