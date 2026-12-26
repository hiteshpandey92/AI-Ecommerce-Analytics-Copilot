
"""SQLite helpers for the AI E-commerce Analytics Copilot."""

from pathlib import Path
import sqlite3
import time
import pandas as pd

DB_PATH = Path(__file__).parent / "ecommerce.db"
MAX_ROWS = 10000
QUERY_TIMEOUT_SECONDS = 10


def _configure_read_only(conn):
    conn.execute("PRAGMA query_only = ON")

    start_time = time.monotonic()

    conn.set_progress_handler(
        lambda: 1 if time.monotonic() - start_time > QUERY_TIMEOUT_SECONDS else 0,
        1000
    )

    blocked = {
        sqlite3.SQLITE_INSERT,
        sqlite3.SQLITE_UPDATE,
        sqlite3.SQLITE_DELETE,
        sqlite3.SQLITE_CREATE_INDEX,
        sqlite3.SQLITE_CREATE_TABLE,
        sqlite3.SQLITE_CREATE_TEMP_INDEX,
        sqlite3.SQLITE_CREATE_TEMP_TABLE,
        sqlite3.SQLITE_CREATE_TEMP_TRIGGER,
        sqlite3.SQLITE_CREATE_TEMP_VIEW,
        sqlite3.SQLITE_CREATE_TRIGGER,
        sqlite3.SQLITE_CREATE_VIEW,
        sqlite3.SQLITE_DROP_INDEX,
        sqlite3.SQLITE_DROP_TABLE,
        sqlite3.SQLITE_DROP_TEMP_INDEX,
        sqlite3.SQLITE_DROP_TEMP_TABLE,
        sqlite3.SQLITE_DROP_TEMP_TRIGGER,
        sqlite3.SQLITE_DROP_TEMP_VIEW,
        sqlite3.SQLITE_DROP_TRIGGER,
        sqlite3.SQLITE_DROP_VIEW,
        sqlite3.SQLITE_ALTER_TABLE,
        sqlite3.SQLITE_ATTACH,
        sqlite3.SQLITE_DETACH,
        sqlite3.SQLITE_TRANSACTION,
        sqlite3.SQLITE_SAVEPOINT,
        sqlite3.SQLITE_PRAGMA,
    }

    def authorizer(action, arg1, arg2, database, trigger):
        if action in blocked:
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    conn.set_authorizer(authorizer)


def save_to_database(df: pd.DataFrame) -> int:
    """Persist the complete cleaned dataset for compatibility and local storage."""

    if not isinstance(df, pd.DataFrame):
        raise TypeError("Expected a pandas DataFrame.")

    conn = sqlite3.connect(DB_PATH, timeout=QUERY_TIMEOUT_SECONDS)

    try:
        df.to_sql("orders", conn, if_exists="replace", index=False)
        conn.commit()
        return len(df)

    finally:
        conn.close()


def run_read_only_query(
    query: str,
    dataframe: pd.DataFrame | None = None
) -> pd.DataFrame:
    """Run a read-only SELECT against filtered data when supplied.

    Supplying dataframe creates a temporary in-memory database, ensuring SQL
    Analysis uses exactly the same rows as the dashboard filters.

    Without it, the function reads the persisted local database.
    """

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Please enter a SQL query.")

    if dataframe is not None:

        if not isinstance(dataframe, pd.DataFrame):
            raise TypeError("Filtered data must be a pandas DataFrame.")

        conn = sqlite3.connect(
            ":memory:",
            timeout=QUERY_TIMEOUT_SECONDS
        )

        try:
            dataframe.to_sql(
                "orders",
                conn,
                if_exists="replace",
                index=False
            )

            _configure_read_only(conn)

            cursor = conn.execute(query)

            if cursor.description is None:
                raise ValueError(
                    "Only read-only SELECT queries are allowed."
                )

            rows = cursor.fetchmany(MAX_ROWS + 1)

            if len(rows) > MAX_ROWS:
                raise ValueError(
                    f"Query returned more than {MAX_ROWS:,} rows. "
                    "Add a LIMIT clause."
                )

            return pd.DataFrame(
                rows,
                columns=[item[0] for item in cursor.description]
            )

        finally:
            conn.close()

    if not DB_PATH.exists():
        raise FileNotFoundError(
            "The SQLite database has not been created yet."
        )

    uri = f"file:{DB_PATH.as_posix()}?mode=ro"

    conn = sqlite3.connect(
        uri,
        uri=True,
        timeout=QUERY_TIMEOUT_SECONDS
    )

    try:
        _configure_read_only(conn)

        cursor = conn.execute(query)

        if cursor.description is None:
            raise ValueError(
                "Only read-only SELECT queries are allowed."
            )

        rows = cursor.fetchmany(MAX_ROWS + 1)

        if len(rows) > MAX_ROWS:
            raise ValueError(
                f"Query returned more than {MAX_ROWS:,} rows. "
                "Add a LIMIT clause."
            )

        return pd.DataFrame(
            rows,
            columns=[item[0] for item in cursor.description]
        )

    finally:
        conn.close()
