"""Run the PostgreSQL integration tests against a temporary local server.

Usage:
    python scripts/test_postgres.py

Requires the development dependency pgserver. Data is stored in an
``opportunity-agent-pgdata`` directory under the system temporary
directory by default; override with PGSERVER_DATA.
"""

import os
import tempfile
from pathlib import Path

import pgserver
import pytest

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = Path(tempfile.gettempdir()) / "opportunity-agent-pgdata"
DATA_DIR = Path(os.getenv("PGSERVER_DATA") or DEFAULT_DATA_DIR)

server = pgserver.get_server(DATA_DIR, cleanup_mode="stop")
os.environ["TEST_POSTGRES_URL"] = server.get_uri()

raise SystemExit(
    pytest.main([str(ROOT / "tests" / "test_postgres.py"), "-q"])
)