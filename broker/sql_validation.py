import sqlglot
from sqlglot import exp


BLOCKED_FUNCTIONS = {
    "SLEEP",
    "BENCHMARK",
    "GET_LOCK",
    "RELEASE_LOCK",
    "LOAD_FILE",
    "INTO_OUTFILE",
    "INTO_DUMPFILE"
}


def validate_read_only_sql(query: str):

    if not query or not query.strip():
        return False, "SQL query cannot be empty."

    try:
        statements = sqlglot.parse(query, read="mysql")

        if len(statements) != 1 or statements[0] is None:
            return False, "Only one SQL statement is allowed."

        parsed_query = statements[0]

        if not isinstance(parsed_query, exp.Select):
            return False, "Only SELECT queries are allowed."

        if parsed_query.find(exp.Into):
            return False, "SELECT INTO operations are not allowed."

        if parsed_query.args.get("locks"):
            return False, "Locking clauses are not allowed."

        for function in parsed_query.find_all(exp.Func):

            function_name = function.sql_name().upper()

            if function_name == "ANONYMOUS":
                function_name = function.name.upper()

            if function_name in BLOCKED_FUNCTIONS:
                return False, f"The SQL function {function_name} is not allowed."

        return True, "SQL query validated successfully."

    except Exception:
        return False, "Invalid SQL syntax."