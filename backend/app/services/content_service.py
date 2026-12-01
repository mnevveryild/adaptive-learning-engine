import threading
from collections.abc import Callable
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import LLMResponseError
from app.db.models import GeneratedContent

ContentKey = tuple[str, int, str]

_locks: dict[ContentKey, threading.Lock] = {}
_locks_guard = threading.Lock()


def _lock_for(key: ContentKey) -> threading.Lock:
    with _locks_guard:
        return _locks.setdefault(key, threading.Lock())


def find_content(session: Session, unit_id: str, day: int, level: str) -> GeneratedContent | None:
    return session.scalars(
        select(GeneratedContent).where(
            GeneratedContent.unit_id == unit_id,
            GeneratedContent.day == day,
            GeneratedContent.level == level,
        )
    ).first()


def get_or_create_content(
    session: Session,
    unit_id: str,
    day: int,
    level: str,
    version: str,
    generate_payload: Callable[[], dict[str, Any]],
) -> GeneratedContent:
    existing = find_content(session, unit_id, day, level)
    if existing is not None and existing.content_version == version:
        return existing

    with _lock_for((unit_id, day, level)):
        session.expire_all()
        existing = find_content(session, unit_id, day, level)
        if existing is not None and existing.content_version == version:
            return existing
        return _generate_and_save(session, existing, unit_id, day, level, version, generate_payload)


def _generate_and_save(
    session: Session,
    existing: GeneratedContent | None,
    unit_id: str,
    day: int,
    level: str,
    version: str,
    generate_payload: Callable[[], dict[str, Any]],
) -> GeneratedContent:
    try:
        payload = generate_payload()
    except LLMResponseError:
        if existing is not None:
            return existing
        raise

    if existing is None:
        content = GeneratedContent(unit_id=unit_id, day=day, level=level)
        session.add(content)
    else:
        content = existing

    content.payload = payload
    content.content_version = version
    content.created_at = datetime.now(UTC)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        saved = find_content(session, unit_id, day, level)
        if saved is None:
            raise
        return saved
    return content