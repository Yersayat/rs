from __future__ import annotations

import os
from dataclasses import dataclass

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None


@dataclass(frozen=True)
class DatabaseSettings:
    server: str
    database: str
    user: str
    password: str
    driver: str = "ODBC Driver 18 for SQL Server"
    trust_certificate: bool = True
    encrypt: bool = False


def load_settings() -> DatabaseSettings:
    if load_dotenv is not None:
        load_dotenv()

    return DatabaseSettings(
        server=os.getenv("DB_SERVER", "localhost"),
        database=os.getenv("DB_NAME", "mdb"),
        user=os.getenv("DB_USER", "sa"),
        password=os.getenv("DB_PASSWORD", ""),
        driver=os.getenv("DB_DRIVER", "ODBC Driver 18 for SQL Server"),
        trust_certificate=os.getenv("DB_TRUST_CERTIFICATE", "yes").lower() in {"1", "true", "yes"},
        encrypt=os.getenv("DB_ENCRYPT", "no").lower() in {"1", "true", "yes"},
    )
