import time
from datetime import date, datetime
from decimal import Decimal

from local_connector.broker_client import (
    fetch_next_query,
    send_query_result
)
from local_connector.database import execute_read_only_query


def make_json_safe(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()

    if isinstance(value, Decimal):
        return str(value)

    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")

    return value


def process_query(query_data):
    query_id = query_data.get("query_id")
    query = query_data.get("query")

    if not query_id or not query:
        print("Invalid query received.")
        return

    print(f"\nProcessing query: {query_id}")

    try:
        result = execute_read_only_query(query)

        safe_rows = [
            [make_json_safe(value) for value in row]
            for row in result["rows"]
        ]

        safe_result = {
            "columns": result["columns"],
            "rows": safe_rows,
            "message": result["message"]
        }

        response = send_query_result(
            query_id,
            "completed",
            result=safe_result
        )

        if response:
            print("Query completed and result sent successfully.")
        else:
            print("Result submission failed.")

    except Exception as error:
        print("Query execution failed:", error)

        send_query_result(
            query_id,
            "failed",
            error=str(error)
        )


def run_worker():
    print("AI SQL Assistant Connector Started!")
    print("Waiting for SQL queries...")
    print("Press CTRL + C to stop.\n")

    try:
        while True:
            query_data = fetch_next_query()

            if not query_data:
                time.sleep(5)
                continue

            if query_data.get("status") == "idle":
                time.sleep(3)
                continue

            if query_data.get("query_id"):
                process_query(query_data)

            else:
                time.sleep(3)

    except KeyboardInterrupt:
        print("\nConnector stopped safely.")


if __name__ == "__main__":
    run_worker()