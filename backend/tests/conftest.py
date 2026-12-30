from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, make_url, text
from sqlmodel import Session, SQLModel, create_engine

from app.core.config import settings
from app.core.db import get_session
from app.main import app
from app.models import login_attempts, refresh_tokens, users  # noqa: F401


@pytest.fixture(scope="session")
def test_engine() -> Iterator[Engine]:
    """개발 DB와 같은 서버에 `<DB 이름>_test`를 만들어 테스트에만 사용한다."""
    dev_url = make_url(settings.database_url.encoded_string())
    test_url = dev_url.set(database=f"{dev_url.database}_test")

    # CREATE DATABASE는 트랜잭션 안에서 실행할 수 없다
    admin_engine = create_engine(dev_url, isolation_level="AUTOCOMMIT")
    with admin_engine.connect() as connection:
        exists = connection.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": test_url.database},
        )
        if not exists:
            connection.execute(text(f'CREATE DATABASE "{test_url.database}"'))
    admin_engine.dispose()

    engine = create_engine(test_url)
    # 이전 실행 뒤에 모델이 바뀌었을 수 있어 새로 만든다
    SQLModel.metadata.drop_all(engine)
    SQLModel.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def session(test_engine: Engine) -> Iterator[Session]:
    """테스트가 끝나면 되돌린다. 코드의 commit은 savepoint까지만 확정한다."""
    with test_engine.connect() as connection:
        transaction = connection.begin()
        with Session(
            bind=connection, join_transaction_mode="create_savepoint"
        ) as session:
            yield session
        transaction.rollback()


@pytest.fixture
def client(session: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_session] = lambda: session
    # Secure 쿠키가 다시 전송되도록 https를 쓴다. IP는 INET 컬럼에 저장할 수 있어야 한다
    yield TestClient(
        app,
        base_url="https://testserver",
        headers={"Origin": settings.cors_origins[0]},
        client=("127.0.0.1", 50000),
    )
    app.dependency_overrides.clear()
