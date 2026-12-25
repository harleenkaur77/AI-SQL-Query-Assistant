import getpass

from utils.database import (
    execute_mysql_query_with_columns
)

config = {
    "host": "localhost",
    "port": 3306,
    "user": input("MySQL Username: "),
    "password": getpass.getpass("MySQL Password: "),
    "database": "ai_sql_assistant"
}

query = """
SELECT name, department, salary
FROM employees
WHERE salary > 45000
"""

try:
    rows, columns = execute_mysql_query_with_columns(
        query, config
    )

    print("\nColumns:", columns)
    print("\nResults:")

    for row in rows:
        print(row)

except Exception as e:
    print("\nError:", e)