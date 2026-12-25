# AI SQL Query Assistant

AI SQL Query Assistant is a Python-based web application that helps users interact with databases using natural language instead of writing SQL queries manually.

The application uses Google Gemini AI to understand user questions and convert them into SQL queries. Users can review and edit the generated queries, execute them, explore database records, and visualize the results through an interactive dashboard.

The main idea behind this project is to make working with databases easier, especially for users who are not very familiar with SQL.

## Features

- **Natural Language to SQL:** Convert everyday questions into SQL queries using Google Gemini AI.
- **Multiple Database Support:** Connect and work with both SQLite and MySQL databases.
- **Query Editing and Execution:** Review generated SQL queries, make changes if needed, and execute them.
- **SQL Validation:** Validate queries before execution and restrict database operations to read-only queries.
- **Database Explorer:** View available tables and their structures.
- **Data Visualization:** Explore query results through interactive charts and graphs.
- **Query History:** Access previously generated and executed queries.
- **Data Export:** Download query results in CSV and Excel formats.
- **Interactive Dashboard:** A simple interface built with Streamlit for managing database operations.

## Application Preview

### Home Page
![Home Page](screenshots/home.png)

### SQL Workspace
![SQL Workspace](screenshots/sql-workspace.png)

### Query Results
![Query Results](screenshots/query-results.png)

### Analytics Dashboard
![Analytics Dashboard](screenshots/analytics.png)

## Technologies Used

- Python
- Streamlit
- Google Gemini AI
- SQLite
- MySQL
- Pandas
- Plotly
- OpenPyXL

## Project Structure

```text
AI-SQL-Query-Assistant/
│
├── .streamlit/
│   └── config.toml
│
├── assets/
│   └── style.css
│
├── database/
│   └── company_database.db
│
├── screenshots/
│   ├── home.png
│   ├── sql-workspace.png
│   ├── query-results.png
│   └── analytics.png
│
├── utils/
│   ├── ai_engine.py
│   ├── database.py
│   └── sql_validator.py
│
├── app.py
├── README.md
├── requirements.txt
├── .env.example
└── .gitignore
```

## Getting Started

Follow these steps to run the project on your local machine.

### 1. Clone the Repository

```bash
git clone YOUR_REPOSITORY_URL
```

### 2. Open the Project Directory

```bash
cd AI-SQL-Query-Assistant
```

### 3. Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```bash
venv\Scripts\activate
```

### 4. Install Required Packages

```bash
pip install -r requirements.txt
```

### 5. Configure the Gemini API Key

Create a `.env` file in the root directory and add your Gemini API key:

```env
GEMINI_API_KEY=your_api_key_here
```

Make sure not to upload your actual API key to GitHub.

### 6. Run the Application

```bash
streamlit run app.py
```

The application will open in your default web browser.

## Example Questions

You can interact with your database by asking questions such as:

- Show all students.
- Find students with a CGPA greater than 8.5.
- Count the total number of students.
- Show the average CGPA department-wise.
- Display student names along with their department names.
- Find the top 10 students based on CGPA.

The application generates the corresponding SQL query, which can be reviewed and executed through the SQL Workspace.

## What I Learned

While building this project, I worked with Python, database connectivity, SQL query execution, and AI integration.

I also gained practical experience in:
- Integrating Google Gemini AI into a Python application.
- Working with relational databases using SQLite and MySQL.
- Processing query results using Pandas.
- Creating interactive dashboards with Streamlit.
- Validating SQL queries before execution.
- Handling database errors and managing application state.

## Future Improvements

Some areas I would like to improve further include:
- Adding support for more database systems.
- Improving query generation accuracy.
- Adding advanced data filtering and pagination.
- Introducing more visualization options.
- Deploying the application for public access.
