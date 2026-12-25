from utils.database import create_tables, insert_sample_data, create_connection

# Create tables
create_tables()

# Insert sample data
insert_sample_data()

# Establish database connection
connection = create_connection()
cursor = connection.cursor()

# Display employee records
cursor.execute("SELECT * FROM employees")

records = cursor.fetchall()

print("\nEmployee Records:")
for record in records:
    print(record)

# Check available tables
cursor.execute("""
    SELECT name FROM sqlite_master
    WHERE type='table'
""")

tables = cursor.fetchall()

print("\nAvailable Tables:")
for table in tables:
    print(table[0])

# Count employees
cursor.execute("SELECT COUNT(*) FROM employees")

count = cursor.fetchone()

print("\nTotal Employees:", count[0])

# Close connection at the end
connection.close()

from utils.database import execute_query

# Test reusable SQL function

query = """SELECT department, AVG(salary)
FROM employees
GROUP BY department"""

result = execute_query(query)

print("\nEmployees earning above 50000:")

for employee in result:
    print(employee)