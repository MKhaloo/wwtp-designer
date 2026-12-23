import os
import tempfile
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

TEST_DATABASE = Path(tempfile.gettempdir()) / f"nww-api-tests-{uuid.uuid4().hex}.db"
os.environ["DATABASE_URL"] = f"sqlite:///{TEST_DATABASE.as_posix()}"
os.environ["APP_ENV"] = "test"
os.environ["ALLOW_ANONYMOUS_DEV"] = "true"

from app.core.database import Base, engine
from app.main import app


@pytest.fixture(scope="session", autouse=True)
def disposable_database():
    yield
    engine.dispose()
    TEST_DATABASE.unlink(missing_ok=True)


@pytest.fixture()
def client():
    # The only destructive schema reset in the application is explicitly
    # confined to this unique disposable test database.
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)
