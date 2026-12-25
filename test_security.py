import sqlite3
import tempfile
import os

from utils.database import execute_query
from utils.sql_validator import validate_sql


# =====================================================
# 1. SQL VALIDATOR TESTS
# =====================================================

def test_sql_validator():

    print("\n========== SQL VALIDATOR TESTS ==========")

    test_cases = [
        ("SELECT * FROM employees", True),
        ("DROP TABLE employees", False),
        ("DELETE FROM employees", False),
        ("UPDATE employees SET salary = 50000", False),
        ("INSERT INTO employees VALUES (1)", False),
        ("SELECT * FROM employees; DROP TABLE employees", False),
        ("", False),
        ("SELECT * FROM employees; SELECT * FROM users", False),
        ("SELECT * FROM employees WHERE id = 1", True),
    ]

    passed = 0

    for query, expected in test_cases:

        is_valid, message = validate_sql(query)

        success = is_valid == expected

        if success:
            passed += 1

        print(
            f"{'PASS' if success else 'FAIL'}: {query or '[EMPTY QUERY]'}"
        )

    print(f"\nValidator Results: {passed}/{len(test_cases)} passed")


# =====================================================
# 2. DATABASE READ-ONLY TESTS
# =====================================================

def test_database_security():

    print("\n========== DATABASE SECURITY TESTS ==========")

    test_db = tempfile.NamedTemporaryFile(
        suffix=".db",
        delete=False
    )

    db_path = test_db.name
    test_db.close()

    try:

        # Create temporary test database
        conn = sqlite3.connect(db_path)

        conn.execute("""
            CREATE TABLE employees (
                id INTEGER,
                name TEXT,
                salary INTEGER
            )
        """)

        conn.execute("""
            INSERT INTO employees
            VALUES (1, 'Harleen', 50000)
        """)

        conn.commit()
        conn.close()

        test_cases = [

            # Normal SELECT
            ("SELECT * FROM employees", True),

            # Dangerous operations
            ("DELETE FROM employees", False),
            ("DROP TABLE employees", False),
            ("UPDATE employees SET salary=1000", False),
            ("INSERT INTO employees VALUES (2,'Test',1000)", False),

            # Multiple statements
            ("SELECT * FROM employees; DROP TABLE employees", False),

            # Dangerous SQLite function
            ("SELECT load_extension('test')", False),

            # PRAGMA restrictions
            ("PRAGMA user_version", False),

            # Valid calculation
            ("SELECT 10 + 20", True),

            # Comment-based query
            ("SELECT * FROM employees -- comment", True),
        ]

        passed = 0

        for query, expected in test_cases:

            try:

                execute_query(query, db_path)
                success = True

            except Exception:

                success = False

            if success == expected:
                passed += 1

            print(
                f"{'PASS' if success == expected else 'FAIL'}: {query}"
            )

        print(
            f"\nDatabase Results: {passed}/{len(test_cases)} passed"
        )

        # Verify original data remains unchanged
        conn = sqlite3.connect(db_path)

        data = conn.execute(
            "SELECT * FROM employees"
        ).fetchall()

        conn.close()

        if data == [(1, "Harleen", 50000)]:
            print("PASS: Original database data remains unchanged.")
        else:
            print("FAIL: Database data was modified.")

    finally:

        if os.path.exists(db_path):
            os.remove(db_path)


# =====================================================
# MAIN
# =====================================================

if __name__ == "__main__":

    test_sql_validator()
    test_database_security()

    print("\n========== SECURITY TESTING COMPLETED ==========")