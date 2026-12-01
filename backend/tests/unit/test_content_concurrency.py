import threading
import time
from pathlib import Path
from typing import Any

from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.db.session import create_db_engine
from app.services.content_service import get_or_create_content


def test_concurrent_requests_generate_only_once(tmp_path: Path) -> None:
    engine = create_db_engine(tmp_path / "test.db")
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(engine)
    calls: list[int] = []

    def slow_generate() -> dict[str, Any]:
        calls.append(1)
        time.sleep(0.3)
        return {"items": []}

    def handle_request() -> None:
        with session_factory() as session:
            get_or_create_content(session, "travel", 1, "B1", "v1", slow_generate)

    requests = [threading.Thread(target=handle_request) for _ in range(2)]
    for request in requests:
        request.start()
    for request in requests:
        request.join()

    engine.dispose()
    assert len(calls) == 1