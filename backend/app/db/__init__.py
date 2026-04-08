"""Database package exports with assignment forwarding for test overrides."""

import sys
import types

from app.db import database as _database
from app.db.database import Base, async_session_maker, engine, get_db, get_sync_db, init_db


class _DBModule(types.ModuleType):
    def __setattr__(self, name, value):
        super().__setattr__(name, value)
        if hasattr(_database, name):
            setattr(_database, name, value)


sys.modules[__name__].__class__ = _DBModule


__all__ = [
    "Base",
    "engine",
    "async_session_maker",
    "get_db",
    "get_sync_db",
    "init_db",
]
