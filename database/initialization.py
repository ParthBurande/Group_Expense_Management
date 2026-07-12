from __future__ import annotations

from sqlalchemy import text

from database.connection import get_engine
from database.models import Base


def initialize_database() -> None:
    """Create missing compatible tables without dropping existing project data."""
    engine = get_engine()
    with engine.begin() as conn:
        conn.execute(text('create extension if not exists "uuid-ossp"'))
    Base.metadata.create_all(engine)
