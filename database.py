
import sqlite3
from pathlib import Path
import pandas as pd
import time

DB_PATH = Path(__file__).parent / "ecommerce.db"

MAX_RESULT_ROWS = 10000
MAX_QUERY_LENGTH = 10000
QUERY_TIMEOUT = 10


# 1. Save cleaned data into SQLite database
# Reserved for trusted application uploads.
def save_to_database(df):
    conn = sqlite3.connect(DB_PATH)

    try:
        df.to_sql("orders", conn, if_exists="replace", index=False)

        count = conn.execute(
            "SELECT COUNT(*) FROM orders"
        ).fetchone()[0]

        return count

    finally:
        conn.close()


# 2. Read all data from SQLite database
def get_database_data():
    conn = sqlite3.connect(DB_PATH)

    try:
        return pd.read_sql_query(
            "SELECT * FROM orders",
            conn
        )

    finally:
        conn.close()


# 3. Find Top 5 Products by Completed Revenue
def get_top_5_products():
    conn = sqlite3.connect(DB_PATH)

    try:
        query = """
        SELECT
            Product,
            ROUND(SUM(Revenue), 2) AS Total_Revenue
        FROM orders
        WHERE LOWER(Payment_Status) = 'completed'
        GROUP BY Product
        ORDER BY Total_Revenue DESC
        LIMIT 5;
        """

        return conn.execute(query).fetchall()

    finally:
        conn.close()


# 4. SQL Security Authorizer
def sql_authorizer(action, arg1, arg2, database_name, trigger_name):

    # Allow reading from the main database only
    if action == sqlite3.SQLITE_READ:
        if database_name in (None, "main"):
            return sqlite3.SQLITE_OK

        return sqlite3.SQLITE_DENY

    # Allow SELECT statements
    if action == sqlite3.SQLITE_SELECT:
        return sqlite3.SQLITE_OK

    # Allow analytical SQL functions
    if action == sqlite3.SQLITE_FUNCTION:

        function_name = (arg2 or arg1 or "").lower()

        # Block extension loading
        if function_name == "load_extension":
            return sqlite3.SQLITE_DENY

        return sqlite3.SQLITE_OK

    # Allow recursive CTE queries
    if action == sqlite3.SQLITE_RECURSIVE:
        return sqlite3.SQLITE_OK

    # Block every other database operation
    return sqlite3.SQLITE_DENY


# 5. Execute Read-Only SQL Queries
def run_read_only_query(query):

    if not query or not query.strip():
        raise ValueError("Please enter a SQL query.")

    query = query.strip()

    if len(query) > MAX_QUERY_LENGTH:
        raise ValueError(
            "SQL query is too long. Maximum 10,000 characters allowed."
        )

    # Open database in read-only mode
    database_uri = DB_PATH.resolve().as_uri() + "?mode=ro"

    conn = sqlite3.connect(
        database_uri,
        uri=True,
        timeout=10
    )

    try:
        # Extra database protection
        conn.execute("PRAGMA query_only = ON")

        # Set query execution time limit
        deadline = time.monotonic() + QUERY_TIMEOUT

        def stop_long_query():
            return int(time.monotonic() > deadline)

        conn.set_progress_handler(stop_long_query, 1000)

        # Apply SQL security rules
        conn.set_authorizer(sql_authorizer)

        # Execute only one SQL statement
        cursor = conn.execute(query)

        if cursor.description is None:
            raise ValueError(
                "Please use a SELECT query that returns a result table."
            )

        columns = [column[0] for column in cursor.description]

        # Fetch maximum 10,000 records
        rows = cursor.fetchmany(MAX_RESULT_ROWS + 1)

        if len(rows) > MAX_RESULT_ROWS:
            raise ValueError(
                "Too many records returned. Please use LIMIT "
                "to return a maximum of 10,000 records."
            )

        return pd.DataFrame(rows, columns=columns)

    except sqlite3.DatabaseError as error:
        raise ValueError(
            "SQL query blocked or invalid. "
            "Only read-only analytical SQL queries are allowed. "
            f"Details: {error}"
        ) from error

    finally:
        conn.close()
