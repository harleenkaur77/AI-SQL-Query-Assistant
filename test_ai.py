from utils.ai_engine import generate_sql

schema = """
employees(employee_id, name, department, salary, city, experience)
departments(department_id, department_name, location)
projects(project_id, project_name, employee_id)
"""

question = "Show employees whose salary is greater than 50000"

result = generate_sql(question, schema)

print("\nGenerated SQL:")
print(result)