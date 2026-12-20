from pathlib import Path

import psycopg
import pytest


@pytest.fixture
def db():
    password = Path(__file__).resolve().parents[1] / ".local" / "app_password"
    with (
        psycopg.connect(
            host="127.0.0.1",
            port=55432,
            dbname="docmind",
            user="docmind_app",
            password=password.read_text(encoding="ascii").strip(),
            connect_timeout=5,
        ) as connection,
        connection.transaction(force_rollback=True),
    ):
        yield connection
