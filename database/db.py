
import os
import sqlite3
from pathlib import Path

from database.schema import SCHEMA_SQL


# Keep personal data outside the source-code folder.
LOCAL_APP_DATA = Path(
    os.environ.get(
        "LOCALAPPDATA",
        Path.home() / "AppData" / "Local"
    )
)

APP_DATA_DIR = LOCAL_APP_DATA / "DayFlow"
DB_PATH = APP_DATA_DIR / "dayflow.db"


def get_connection():
    """Create and return a connection to the DayFlow database."""

    APP_DATA_DIR.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(DB_PATH)

    # Allows us to access columns by name as well as by position.
    connection.row_factory = sqlite3.Row

    # Makes SQLite enforce foreign-key relationships.
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database():
    """Create the database and its tables if they do not exist."""

    connection = get_connection()

    try:
        connection.executescript(SCHEMA_SQL)
        connection.execute("PRAGMA user_version = 1")
        connection.commit()
    finally:
        connection.close()
