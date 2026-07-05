import sqlite3
from contextlib import contextmanager

from flask import current_app


def get_connection():
    """
    Open a new connection to the SQLite database configured for this app.

    Prefer get_db_cursor() below for normal route code - it guarantees the
    connection and cursor get closed even if an exception is raised. This
    is kept around for the couple of call sites that need the raw
    connection object.
    """
    return sqlite3.connect(current_app.config["DATABASE_PATH"])


@contextmanager
def get_db_cursor():
    """
    Context manager that opens a connection + cursor and guarantees both
    are closed on the way out, whether the block succeeds, returns early,
    or raises.

    Usage:
        with get_db_cursor() as (conn, cursor):
            cursor.execute(...)
            conn.commit()
    """
    conn = get_connection()
    cursor = conn.cursor()
    try:
        yield conn, cursor
    finally:
        cursor.close()
        conn.close()
