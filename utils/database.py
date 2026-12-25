import sqlite3
import time
from pathlib import Path


# =====================================================
# DATABASE PATH
# =====================================================

BASE_DIR = Path(__file__).resolve().parent.parent

DB_PATH = BASE_DIR / "database" / "company_database.db"


# =====================================================
# SQLITE SECURITY
# =====================================================

def authorize_query(action, arg1, arg2, database_name, trigger_name):

    allowed_actions = {
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_FUNCTION,
        sqlite3.SQLITE_RECURSIVE
    }

    if action in allowed_actions:
        return sqlite3.SQLITE_OK

    return sqlite3.SQLITE_DENY


# =====================================================
# SQLITE READ-ONLY CONNECTION
# =====================================================

def get_readonly_connection(db_path=None, secure=True):

    if db_path is None:
        db_path = DB_PATH

    db_path = Path(db_path)

    if not db_path.exists():
        raise FileNotFoundError(
            f"Database file not found: {db_path}"
        )

    database_uri = db_path.resolve().as_uri() + "?mode=ro"

    connection = sqlite3.connect(
        database_uri,
        uri=True,
        timeout=10
    )

    if secure:

        connection.set_authorizer(authorize_query)

    return connection


# =====================================================
# SQLITE QUERY EXECUTION WITH TIME LIMIT
# =====================================================

def run_limited_query(connection, query):

    start_time = time.monotonic()

    timeout_seconds = 5

    def query_timeout():

        elapsed = time.monotonic() - start_time

        if elapsed > timeout_seconds:
            return 1

        return 0

    connection.set_progress_handler(
        query_timeout,
        1000
    )

    cursor = connection.cursor()

    try:

        cursor.execute(query)

        rows = cursor.fetchmany(10001)

        if len(rows) > 10000:

            raise ValueError(
                "Query returned more than 10000 rows. "
                "Please add LIMIT or filters."
            )

        return rows

    finally:

        connection.set_progress_handler(None, 0)


# =====================================================
# SQLITE SELECT QUERY
# =====================================================

def execute_query(query, db_path=None):

    if not query or not query.strip():

        raise ValueError(
            "SQL query cannot be empty."
        )

    query = query.strip().rstrip(";").strip()

    if not query.upper().startswith("SELECT"):

        raise ValueError(
            "Only SELECT queries are allowed."
        )

    if ";" in query:

        raise ValueError(
            "Multiple SQL statements are not allowed."
        )

    connection = None

    try:

        connection = get_readonly_connection(
            db_path,
            secure=True
        )

        rows = run_limited_query(
            connection,
            query
        )

        return rows

    except Exception as e:

        raise ValueError(
            f"SQLite Query Error: {e}"
        )

    finally:

        if connection:
            connection.close()


# =====================================================
# SQLITE QUERY WITH COLUMN NAMES
# =====================================================

def execute_query_with_columns(query, db_path=None):

    if not query or not query.strip():

        raise ValueError(
            "SQL query cannot be empty."
        )

    query = query.strip().rstrip(";").strip()

    if not query.upper().startswith("SELECT"):

        raise ValueError(
            "Only SELECT queries are allowed."
        )

    if ";" in query:

        raise ValueError(
            "Multiple SQL statements are not allowed."
        )

    connection = None

    try:

        connection = get_readonly_connection(
            db_path,
            secure=True
        )

        start_time = time.monotonic()

        timeout_seconds = 5

        def query_timeout():

            return (
                1
                if time.monotonic() - start_time > timeout_seconds
                else 0
            )

        connection.set_progress_handler(
            query_timeout,
            1000
        )

        cursor = connection.cursor()

        cursor.execute(query)

        columns = [
            description[0]
            for description in cursor.description
        ]

        rows = cursor.fetchmany(10001)

        if len(rows) > 10000:

            raise ValueError(
                "Query returned more than 10000 rows. "
                "Please add LIMIT or filters."
            )

        return rows, columns

    except Exception as e:

        raise ValueError(
            f"SQLite Query Error: {e}"
        )

    finally:

        if connection:
            connection.close()


# =====================================================
# SQLITE DATABASE TABLES
# =====================================================

def get_database_tables(db_path=None):

    connection = None

    try:

        connection = get_readonly_connection(
            db_path,
            secure=False
        )

        cursor = connection.cursor()

        cursor.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name NOT LIKE 'sqlite_%'
            ORDER BY name
        """)

        return [
            row[0]
            for row in cursor.fetchall()
        ]

    except Exception as e:

        raise ValueError(
            f"SQLite Table Detection Error: {e}"
        )

    finally:

        if connection:
            connection.close()


# =====================================================
# SQLITE DATABASE SCHEMA
# =====================================================

def get_database_schema(db_path=None):

    connection = None

    try:

        connection = get_readonly_connection(
            db_path,
            secure=False
        )

        tables = get_database_tables(db_path)

        schema = ""

        cursor = connection.cursor()

        for table_name in tables:

            safe_table = table_name.replace(
                '"',
                '""'
            )

            cursor.execute(
                f'PRAGMA table_info("{safe_table}")'
            )

            columns = cursor.fetchall()

            schema += f"\nTable: {table_name}\n"
            schema += "Columns:\n"

            for column in columns:

                column_name = column[1]
                data_type = column[2]

                schema += (
                    f"- {column_name} ({data_type})\n"
                )

        return schema

    except Exception as e:

        raise ValueError(
            f"SQLite Schema Detection Error: {e}"
        )

    finally:

        if connection:
            connection.close()


# =====================================================
# MYSQL READ-ONLY CONNECTION
# =====================================================

def get_mysql_connection(config):

    import mysql.connector

    required_fields = [
        "host",
        "port",
        "user",
        "password",
        "database"
    ]

    for field in required_fields:

        if field not in config:

            raise ValueError(
                f"Missing MySQL configuration: {field}"
            )

    try:

        connection = mysql.connector.connect(
            host=config["host"],
            port=int(config["port"]),
            user=config["user"],
            password=config["password"],
            database=config["database"],
            connection_timeout=10
        )

        connection.start_transaction(
            readonly=True
        )

        return connection

    except mysql.connector.Error as e:

        raise ValueError(
            f"MySQL Connection Error: {e}"
        )


# =====================================================
# MYSQL DATABASE SCHEMA
# =====================================================

def get_mysql_database_schema(config):

    connection = None

    try:

        connection = get_mysql_connection(config)

        cursor = connection.cursor()

        cursor.execute("""
            SELECT TABLE_NAME, COLUMN_NAME, DATA_TYPE
            FROM INFORMATION_SCHEMA.COLUMNS
            WHERE TABLE_SCHEMA = %s
            ORDER BY TABLE_NAME, ORDINAL_POSITION
        """, (config["database"],))

        results = cursor.fetchall()

        schema = ""

        current_table = None

        for table_name, column_name, data_type in results:

            if table_name != current_table:

                schema += f"\nTable: {table_name}\n"
                schema += "Columns:\n"

                current_table = table_name

            schema += (
                f"- {column_name} ({data_type})\n"
            )

        return schema

    except Exception as e:

        raise ValueError(
            f"MySQL Schema Detection Error: {e}"
        )

    finally:

        if connection and connection.is_connected():
            connection.close()


# =====================================================
# MYSQL DATABASE TABLES
# =====================================================

def get_mysql_database_tables(config):

    connection = None

    try:

        connection = get_mysql_connection(config)

        cursor = connection.cursor()

        cursor.execute("SHOW TABLES")

        return [
            row[0]
            for row in cursor.fetchall()
        ]

    except Exception as e:

        raise ValueError(
            f"MySQL Table Detection Error: {e}"
        )

    finally:

        if connection and connection.is_connected():
            connection.close()


# =====================================================
# MYSQL SELECT QUERY EXECUTION
# =====================================================

def execute_mysql_query_with_columns(query, config):

    connection = None

    if not query or not query.strip():

        raise ValueError(
            "SQL query cannot be empty."
        )

    query = query.strip().rstrip(";").strip()

    if not query.upper().startswith("SELECT"):

        raise ValueError(
            "Only SELECT queries are allowed."
        )

    if ";" in query:

        raise ValueError(
            "Multiple SQL statements are not allowed."
        )

    try:

        connection = get_mysql_connection(config)

        cursor = connection.cursor()

        safe_query = (
            "SELECT /*+ MAX_EXECUTION_TIME(5000) */"
            + query[6:]
        )

        cursor.execute(safe_query)

        columns = [
            description[0]
            for description in cursor.description
        ]

        rows = cursor.fetchmany(10001)

        if len(rows) > 10000:

            raise ValueError(
                "Query returned more than 10000 rows. "
                "Add LIMIT or filters."
            )

        return rows, columns

    except Exception as e:

        raise ValueError(
            f"MySQL Query Execution Error: {e}"
        )

    finally:

        if connection and connection.is_connected():
            connection.close()