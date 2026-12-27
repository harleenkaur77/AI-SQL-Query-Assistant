import os
import mysql.connector

from dotenv import load_dotenv
from pathlib import Path

from local_connector.sql_validation import validate_read_only_sql


# =====================================================
# LOAD ENVIRONMENT VARIABLES
# =====================================================

ENV_PATH = Path(__file__).resolve().parent / ".env"

load_dotenv(ENV_PATH, override=True)


# =====================================================
# MYSQL CONNECTION
# =====================================================

def get_mysql_connection():

    load_dotenv(ENV_PATH, override=True)

    required_fields = [
        "MYSQL_HOST",
        "MYSQL_PORT",
        "MYSQL_USER",
        "MYSQL_PASSWORD",
        "MYSQL_DATABASE"
    ]

    for field in required_fields:

        if not os.getenv(field):
            raise RuntimeError(
                f"Missing MySQL configuration: {field}"
            )

    connection = None

    try:

        connection = mysql.connector.connect(

            host=os.getenv("MYSQL_HOST"),

            port=int(os.getenv("MYSQL_PORT", "3306")),

            user=os.getenv("MYSQL_USER"),

            password=os.getenv("MYSQL_PASSWORD"),

            database=os.getenv("MYSQL_DATABASE"),

            connection_timeout=10,

            autocommit=False
        )

        if not connection.is_connected():

            raise RuntimeError(
                "Unable to connect to MySQL."
            )

        cursor = connection.cursor()

        try:

            cursor.execute(
                "SET SESSION MAX_EXECUTION_TIME = 5000"
            )

        finally:

            cursor.close()

        return connection

    except Exception as error:

        if connection and connection.is_connected():
            connection.close()

        raise RuntimeError(
            f"MySQL connection failed: {error}"
        )


# =====================================================
# MYSQL READ-ONLY QUERY EXECUTION
# =====================================================

def execute_read_only_query(query):

    # ---------------------------------------------
    # BASIC QUERY VALIDATION
    # ---------------------------------------------

    if not query or not isinstance(query, str):

        raise ValueError(
            "SQL query cannot be empty."
        )

    query = query.strip()

    # ---------------------------------------------
    # SQL SECURITY VALIDATION
    # ---------------------------------------------

    is_valid, message = validate_read_only_sql(query)

    if not is_valid:

        raise ValueError(message)

    connection = None
    cursor = None

    try:

        # -----------------------------------------
        # CONNECT TO MYSQL
        # -----------------------------------------

        connection = get_mysql_connection()

        if not connection or not connection.is_connected():

            raise RuntimeError(
                "Database connection failed."
            )

        # -----------------------------------------
        # START READ-ONLY TRANSACTION
        # -----------------------------------------

        connection.start_transaction(
            readonly=True
        )

        # -----------------------------------------
        # EXECUTE QUERY
        # -----------------------------------------

        cursor = connection.cursor()

        cursor.execute(query)

        if cursor.description is None:

            raise ValueError(
                "Query did not return any result columns."
            )

        # -----------------------------------------
        # FETCH COLUMN NAMES
        # -----------------------------------------

        columns = [
            column[0]
            for column in cursor.description
        ]

        # -----------------------------------------
        # FETCH RESULTS
        # -----------------------------------------

        rows = cursor.fetchmany(501)

        if len(rows) > 500:

            rows = rows[:500]

            message = (
                "Results limited to 500 rows."
            )

        else:

            message = (
                "Query executed successfully."
            )

        # -----------------------------------------
        # RETURN RESULTS
        # -----------------------------------------

        return {

            "columns": columns,

            "rows": rows,

            "message": message

        }

    except Exception as error:

        raise RuntimeError(
            f"MySQL Query Execution Error: {error}"
        )

    finally:

        # -----------------------------------------
        # CLEANUP
        # -----------------------------------------

        if cursor:

            cursor.close()

        if connection and connection.is_connected():

            try:

                connection.rollback()

            finally:

                connection.close()