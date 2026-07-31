from __future__ import annotations

from contextlib import contextmanager
from typing import Iterator
from urllib.parse import quote_plus

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from oil_movement_app.config import load_settings


def build_database_url() -> str:
    settings = load_settings()
    params = {
        "DRIVER": settings.driver,
        "SERVER": settings.server,
        "DATABASE": settings.database,
        "UID": settings.user,
        "PWD": settings.password,
        "TrustServerCertificate": "yes" if settings.trust_certificate else "no",
        "Encrypt": "yes" if settings.encrypt else "no",
    }
    odbc = ";".join(f"{key}={value}" for key, value in params.items())
    return f"mssql+pyodbc:///?odbc_connect={quote_plus(odbc)}"


def create_db_engine() -> Engine:
    return create_engine(build_database_url(), future=True, pool_pre_ping=True)


SessionFactory = sessionmaker(autoflush=False, expire_on_commit=False, future=True)


def configure_session_factory(engine: Engine) -> None:
    SessionFactory.configure(bind=engine)


@contextmanager
def session_scope() -> Iterator[Session]:
    session = SessionFactory()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
