import re


def validate_sql(query):

    if not query or not query.strip():
        return False, "SQL query cannot be empty."

    query = query.strip()

    # Remove trailing semicolon
    query = query.rstrip(";").strip()

    # Allow only SELECT queries
    if not re.match(r"^SELECT\b", query, re.IGNORECASE):
        return False, "Only SELECT queries are allowed."

    # Block multiple SQL statements
    if ";" in query:
        return False, "Multiple SQL statements are not allowed."

    # Block dangerous SQL keywords
    forbidden_keywords = [
        "INSERT",
        "UPDATE",
        "DELETE",
        "DROP",
        "ALTER",
        "CREATE",
        "TRUNCATE",
        "REPLACE",
        "ATTACH",
        "DETACH",
        "PRAGMA"
    ]

    pattern = r"\b(" + "|".join(forbidden_keywords) + r")\b"

    if re.search(pattern, query, re.IGNORECASE):
        return False, "Unsafe SQL keyword detected."

    return True, "SQL query is valid."