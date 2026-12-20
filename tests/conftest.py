import pytest

from docmind.ingest import connect


@pytest.fixture
def db():
    with (
        connect() as connection,
        connection.transaction(force_rollback=True),
    ):
        yield connection
