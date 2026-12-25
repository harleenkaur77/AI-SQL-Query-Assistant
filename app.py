import streamlit as st
import pandas as pd
import plotly.express as px
import sqlite3
import tempfile
import os

from pathlib import Path

from utils.database import (
    execute_query_with_columns,
    get_database_schema,
    get_database_tables,
    get_mysql_connection,
    get_mysql_database_schema,
    get_mysql_database_tables,
    execute_mysql_query_with_columns,
    DB_PATH,
)

from utils.ai_engine import generate_sql
from utils.sql_validator import validate_sql
from io import BytesIO

# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="AI SQL Assistant",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# =====================================================
# CUSTOM CSS
# =====================================================

st.markdown(
    """
<style>

.block-container {
    padding-top: 2rem;
    padding-bottom: 2rem;
    max-width: 1400px;
}

.hero-card {
    padding: 55px 45px;
    border-radius: 22px;
    background: linear-gradient(120deg, #0f172a, #1d4ed8, #2563eb);
    color: white;
    margin-bottom: 35px;
    box-shadow: 0 12px 35px rgba(37, 99, 235, 0.18);
}

.hero-card h1 {
    color: white !important;
    font-size: 40px !important;
    font-weight: 800 !important;
    margin-bottom: 18px;
}

.hero-card p {
    color: #dbeafe !important;
    font-size: 17px !important;
    line-height: 1.8;
    max-width: 750px;
}

.section-heading {
    font-size: 26px;
    font-weight: 750;
    margin: 25px 0;
}

.feature-card {
    padding: 28px 24px;
    border-radius: 18px;
    border: 1px solid rgba(128,128,128,0.22);
    min-height: 175px;
    background: var(--secondary-background-color);
    transition: all 0.25s ease;
}

.feature-card:hover {
    transform: translateY(-5px);
    border-color: #3b82f6;
    box-shadow: 0 10px 25px rgba(59,130,246,0.12);
}

.feature-card h3 {
    font-size: 19px !important;
    font-weight: 700 !important;
    margin-bottom: 14px;
}

.feature-card p {
    font-size: 15px !important;
    line-height: 1.7;
    opacity: 0.8;
}

.stButton button {
    border-radius: 10px;
    font-weight: 650;
    min-height: 45px;
    transition: all 0.2s ease;
}

.stButton button:hover {
    transform: translateY(-2px);
}

.app-footer {
    text-align: center;
    padding: 35px 15px;
    margin-top: 45px;
    border-top: 1px solid rgba(128,128,128,0.2);
}

.app-footer h4 {
    font-size: 21px;
    font-weight: 750;
}

.app-footer p {
    font-size: 14px;
    line-height: 1.8;
    opacity: 0.75;
}

.stDataFrame {
    border-radius: 12px;
}

@media (max-width: 768px) {

    .hero-card {
        padding: 30px 22px;
    }

    .hero-card h1 {
        font-size: 28px !important;
    }

    .feature-card {
        margin-bottom: 15px;
    }

}

</style>
""",
    unsafe_allow_html=True,
)


# =====================================================
# SESSION STATE
# =====================================================

defaults = {
    "uploaded_db_path": None,
    "active_db_path": None,
    "database_name": None,
    "database_type": None,
    "mysql_config": None,
    "query_history": [],
    "generated_sql": "",
    "last_question": "",
    "query_result": None,
    "editable_sql": "",
    "result_columns": [],
    "page": "Home",
    "question_input": "",
}

for key, value in defaults.items():

    if key not in st.session_state:
        st.session_state[key] = value


# =====================================================
# HELPER FUNCTIONS
# =====================================================


def is_mysql_database():
    return st.session_state.database_type == "MySQL"


def get_active_database():
    return st.session_state.active_db_path


def reset_query_state():

    st.session_state.query_history = []
    st.session_state.generated_sql = ""
    st.session_state.last_question = ""
    st.session_state.query_result = None
    st.session_state.editable_sql = ""
    st.session_state.result_columns = []
    st.session_state.question_input = ""


# =====================================================
# SQLITE CONNECTION
# =====================================================


def connect_sqlite_database(db_path):

    connection = None

    try:

        db_path = Path(db_path)

        if not db_path.exists():
            raise FileNotFoundError("Database file not found.")

        database_uri = db_path.resolve().as_uri() + "?mode=ro"

        connection = sqlite3.connect(database_uri, uri=True)

        tables = connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type='table'
            AND name NOT LIKE 'sqlite_%'
        """).fetchall()

        if not tables:
            raise ValueError("No tables found in this database.")

        return True

    finally:

        if connection:
            connection.close()


def connect_sample_database():

    if not Path(DB_PATH).exists():

        st.error("Sample database not found.")
        return

    try:

        connect_sqlite_database(DB_PATH)

        old_path = st.session_state.uploaded_db_path

        if old_path and os.path.exists(old_path):

            try:
                os.remove(old_path)
            except OSError:
                pass

        st.session_state.uploaded_db_path = None
        st.session_state.active_db_path = str(DB_PATH)
        st.session_state.mysql_config = None
        st.session_state.database_name = "Sample Company Database"
        st.session_state.database_type = "Sample SQLite"
        st.session_state.page = "Home"

        reset_query_state()

        st.rerun()

    except Exception as e:

        st.error(f"Connection Error: {e}")


def connect_uploaded_database(uploaded_file):

    temp_path = None

    try:

        with tempfile.NamedTemporaryFile(delete=False, suffix=".db") as temp_file:

            temp_file.write(uploaded_file.getvalue())
            temp_path = temp_file.name

        connect_sqlite_database(temp_path)

        old_path = st.session_state.uploaded_db_path

        st.session_state.uploaded_db_path = temp_path
        st.session_state.active_db_path = temp_path
        st.session_state.mysql_config = None
        st.session_state.database_name = uploaded_file.name
        st.session_state.database_type = "Custom SQLite"
        st.session_state.page = "Home"

        reset_query_state()

        if old_path and os.path.exists(old_path):

            try:
                os.remove(old_path)
            except OSError:
                pass

        st.success("SQLite database connected successfully!")

        st.rerun()

    except Exception as e:

        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)

        st.error(f"Database Connection Failed: {e}")


# =====================================================
# MYSQL CONNECTION
# =====================================================


def connect_mysql_database(config):

    connection = None

    try:

        connection = get_mysql_connection(config)

        connection.close()
        connection = None

        old_path = st.session_state.uploaded_db_path

        if old_path and os.path.exists(old_path):

            try:
                os.remove(old_path)
            except OSError:
                pass

        st.session_state.uploaded_db_path = None
        st.session_state.active_db_path = None
        st.session_state.mysql_config = config
        st.session_state.database_name = config["database"]
        st.session_state.database_type = "MySQL"
        st.session_state.page = "Home"

        reset_query_state()

        st.success("MySQL database connected successfully!")

        st.rerun()

    except Exception as e:

        st.error(f"MySQL Connection Failed: {e}")

    finally:

        if connection and connection.is_connected():
            connection.close()


# =====================================================
# DISCONNECT DATABASE
# =====================================================


def disconnect_database():

    old_path = st.session_state.uploaded_db_path

    st.session_state.active_db_path = None
    st.session_state.uploaded_db_path = None
    st.session_state.mysql_config = None
    st.session_state.database_name = None
    st.session_state.database_type = None
    st.session_state.page = "Home"

    reset_query_state()

    if old_path and os.path.exists(old_path):

        try:
            os.remove(old_path)
        except OSError:
            pass

    st.rerun()


# =====================================================
# DATABASE SCHEMA FUNCTIONS
# =====================================================


def get_schema():

    if is_mysql_database():

        return get_mysql_database_schema(st.session_state.mysql_config)

    db_path = get_active_database()

    if not db_path:
        return ""

    return get_database_schema(db_path)


def get_database_tables_for_active_connection():

    if is_mysql_database():

        return get_mysql_database_tables(st.session_state.mysql_config)

    db_path = get_active_database()

    if not db_path:
        return []

    return get_database_tables(db_path)


# =====================================================
# TABLE COLUMN DETECTION
# =====================================================


def quote_identifier(identifier):

    if is_mysql_database():
        return "`" + identifier.replace("`", "``") + "`"

    return '"' + identifier.replace('"', '""') + '"'


def get_table_columns(table_name):

    if is_mysql_database():

        connection = None

        try:

            connection = get_mysql_connection(st.session_state.mysql_config)

            cursor = connection.cursor()

            cursor.execute(
                """
                SELECT COLUMN_NAME
                FROM INFORMATION_SCHEMA.COLUMNS
                WHERE TABLE_SCHEMA = %s
                AND TABLE_NAME = %s
                ORDER BY ORDINAL_POSITION
            """,
                (st.session_state.mysql_config["database"], table_name),
            )

            return [row[0] for row in cursor.fetchall()]

        finally:

            if connection and connection.is_connected():
                connection.close()

    db_path = get_active_database()

    safe_table = quote_identifier(table_name)

    connection = sqlite3.connect(
        Path(db_path).resolve().as_uri() + "?mode=ro", uri=True
    )

    try:

        column_info = connection.execute(f"PRAGMA table_info({safe_table})").fetchall()

        return [col[1] for col in column_info]

    finally:
        connection.close()


# =====================================================
# ACTIVE DATABASE QUERY EXECUTION
# =====================================================


def run_active_query(query):

    if is_mysql_database():

        return execute_mysql_query_with_columns(query, st.session_state.mysql_config)

    return execute_query_with_columns(query, get_active_database())


def run_active_query_rows(query):

    rows, columns = run_active_query(query)

    return rows


# =====================================================
# SUGGESTED QUESTIONS
# =====================================================


def set_suggested_question(question):
    st.session_state.question_input = question


# =====================================================
# HEADER
# =====================================================

st.html("""
<div style="display:flex; justify-content:space-between;
align-items:center; flex-wrap:wrap; gap:15px;">

    <div>
        <h2 style="margin:0; font-weight:800;">
            🤖 AI SQL Assistant
        </h2>

        <p style="margin:3px 0 0 0; opacity:0.65;">
            Ask questions. Generate SQL. Explore your data.
        </p>
    </div>

</div>
""")


# =====================================================
# CONNECTION STATUS
# =====================================================

if st.session_state.database_name:

    st.success(
        f"🟢 Connected: {st.session_state.database_name} "
        f"({st.session_state.database_type})"
    )

else:

    st.info("🔌 No database connected")


st.divider()


# =====================================================
# TOP NAVIGATION
# =====================================================

pages = ["Home", "SQL Workspace", "Tables & Schema", "Analytics", "Query History"]

nav_columns = st.columns(len(pages))

for index, page_name in enumerate(pages):

    with nav_columns[index]:

        button_type = "primary" if st.session_state.page == page_name else "secondary"

        if st.button(
            page_name,
            key=f"nav_{page_name}",
            use_container_width=True,
            type=button_type,
        ):

            st.session_state.page = page_name
            st.rerun()


st.divider()


# =====================================================
# SIDEBAR - DATABASE CONNECTION
# =====================================================

with st.sidebar:

    st.title("🤖 AI SQL Assistant")

    st.caption("Your intelligent database companion")

    st.divider()

    st.subheader("🗄️ Database Connection")

    database_choice = st.selectbox(
        "Select Database Type", ["SQLite", "MySQL"], key="database_type_selector"
    )

    # -------------------------------------------------
    # SQLITE CONNECTION
    # -------------------------------------------------

    if database_choice == "SQLite":

        st.markdown("#### Upload SQLite Database")

        uploaded_file = st.file_uploader(
            "Choose database file",
            type=["db", "sqlite", "sqlite3"],
            key="database_uploader",
        )

        if uploaded_file:

            if st.button("🔌 Connect Uploaded Database", use_container_width=True):

                connect_uploaded_database(uploaded_file)

        st.caption("OR")

        if st.button("📊 Use Sample Database", use_container_width=True):

            connect_sample_database()

    # -------------------------------------------------
    # MYSQL CONNECTION
    # -------------------------------------------------

    elif database_choice == "MySQL":

        st.markdown("#### Connect MySQL Database")

        with st.form("mysql_connection_form"):

            mysql_host = st.text_input("Host", value="localhost")

            mysql_port = st.number_input(
                "Port", min_value=1, max_value=65535, value=3306
            )

            mysql_user = st.text_input("Username", value="root")

            mysql_password = st.text_input(
                "Password",
                type="password",
                autocomplete="off",
                key="mysql_password_input"
            )

            mysql_database = st.text_input("Database Name", value="")

            mysql_submit = st.form_submit_button(
                "🔌 Connect MySQL", use_container_width=True
            )

            if mysql_submit:

                if not mysql_user or not mysql_database:

                    st.error("Username and database name are required.")

                else:

                    mysql_config = {
                        "host": mysql_host,
                        "port": mysql_port,
                        "user": mysql_user,
                        "password": mysql_password,
                        "database": mysql_database,
                    }

                    connect_mysql_database(mysql_config)

    st.divider()

    # -------------------------------------------------
    # CONNECTION STATUS
    # -------------------------------------------------

    st.subheader("Connection Status")

    if st.session_state.database_name:

        st.success("Database Connected")

        st.caption(f"Database: {st.session_state.database_name}")

        st.caption(f"Type: {st.session_state.database_type}")

        if st.button("🔌 Disconnect Database", use_container_width=True):

            disconnect_database()

    else:

        st.warning("No database connected")

        st.caption("Connect a database to start querying.")

    st.divider()

    st.caption("Currently Supported: SQLite | MySQL")

    st.caption("Powered by Gemini AI")


# =====================================================
# HOME PAGE
# =====================================================

if st.session_state.page == "Home":

    st.html("""
        <div class="section-heading">
            ✨ What Can You Do?
        </div>
    """)

    col1, col2, col3 = st.columns(3)

    with col1:

        st.html("""
        <div class="feature-card">
            <h3>🤖 AI SQL Generation</h3>
            <p>
                Convert natural language questions
                into SQL queries using Gemini AI.
            </p>
        </div>
        """)

    with col2:

        st.html("""
        <div class="feature-card">
            <h3>🗄️ Database Explorer</h3>
            <p>
                Connect SQLite or MySQL databases,
                explore tables and understand schemas.
            </p>
        </div>
        """)

    with col3:

        st.html("""
        <div class="feature-card">
            <h3>📊 Data Analytics</h3>
            <p>
                Explore query results through
                interactive charts and visualizations.
            </p>
        </div>
        """)

    st.write("")

    col4, col5, col6 = st.columns(3)

    with col4:

        st.html("""
        <div class="feature-card">
            <h3>⚡ SQL Execution</h3>
            <p>
                Execute validated read-only SQL queries
                and view results instantly.
            </p>
        </div>
        """)

    with col5:

        st.html("""
        <div class="feature-card">
            <h3>📋 Query History</h3>
            <p>
                Keep track of previously generated
                questions and SQL queries.
            </p>
        </div>
        """)

    with col6:

        st.html("""
        <div class="feature-card">
            <h3>📁 Export Results</h3>
            <p>
                Download query results in CSV format
                for further analysis.
            </p>
        </div>
        """)

    st.write("")
    st.write("")

    st.html("""
        <div class="section-heading">
            🚀 Get Started
        </div>
    """)

    if st.session_state.database_name:

        st.success(f"Connected to {st.session_state.database_name}")

        if st.button("Open SQL Workspace →", type="primary", use_container_width=True):

            st.session_state.page = "SQL Workspace"
            st.rerun()

    else:

        st.info(
            "Connect a SQLite or MySQL database using the sidebar "
            "to start exploring your data."
        )

        if st.button("Use Sample Database", type="primary", use_container_width=True):

            connect_sample_database()

    st.html("""
    <div class="app-footer">
        <h4>🤖 AI SQL Assistant</h4>
        <p>
            Built with Python, Streamlit, MySQL, SQLite and Gemini AI.
            <br>
            Intelligent SQL generation made simple.
        </p>
    </div>
    """)


def clear_sql_workspace():

    st.session_state.generated_sql = ""
    st.session_state.editable_sql = ""
    st.session_state.last_question = ""
    st.session_state.query_result = None
    st.session_state.result_columns = []

    st.session_state.question_input = ""
    st.session_state.sql_editor = ""


# =====================================================
# SQL WORKSPACE
# =====================================================

if st.session_state.page == "SQL Workspace":

    st.title("💻 SQL Workspace")

    st.caption("Ask questions in natural language and generate SQL using AI.")

    if not st.session_state.database_name:

        st.warning("Please connect a database from the sidebar first.")

    else:

        st.success(f"Connected to: {st.session_state.database_name}")

        st.markdown("### 💬 Ask Your Question")

        user_question = st.text_area(
            "Enter your question",
            placeholder="Example: Show all employees earning more than 50000",
            height=110,
            key="question_input",
        )

        col1, col2 = st.columns(2)

        with col1:

            generate_button = st.button(
                "✨ Generate SQL", type="primary", use_container_width=True
            )

        with col2:

            clear_button = st.button(
                "🗑️ Clear", use_container_width=True, on_click=clear_sql_workspace
            )

        if generate_button:

            if not user_question.strip():

                st.warning("Please enter a question first.")

            else:

                try:

                    with st.spinner("Generating SQL with Gemini AI..."):

                        database_schema = get_schema()

                        database_dialect = "MySQL" if is_mysql_database() else "SQLite"

                        generated_query = generate_sql(
                            user_question, database_schema, database_dialect
                        )

                        if not generated_query:

                            st.error("AI could not generate SQL.")

                        elif "INVALID_QUESTION" in generated_query:

                            st.warning(
                                "Your question could not be converted "
                                "into a valid SQL query. Please try "
                                "rephrasing it."
                            )

                        else:

                            st.session_state.generated_sql = generated_query
                            st.session_state.editable_sql = generated_query

                            # Reset SQL editor with newly generated query
                            st.session_state.sql_editor = generated_query

                            st.session_state.last_question = user_question
                            st.session_state.query_result = None
                            st.session_state.result_columns = []

                except Exception as e:

                    st.error(f"SQL Generation Error: {e}")

        # -------------------------------------------------
        # GENERATED SQL
        # -------------------------------------------------

        if st.session_state.generated_sql:

            st.divider()

            st.markdown("### 📝 Generated SQL Query")

            edited_sql = st.text_area(
                "You can edit the generated SQL before execution",
                value=st.session_state.editable_sql,
                height=180,
                key="sql_editor",
            )

            st.session_state.editable_sql = edited_sql

            execute_button = st.button(
                "▶️ Execute SQL Query", type="primary", use_container_width=True
            )

            if execute_button:

                is_valid, validation_message = validate_sql(edited_sql)

                if not is_valid:

                    st.error(validation_message)

                else:

                    try:

                        with st.spinner("Executing SQL query..."):

                            rows, columns = run_active_query(edited_sql)

                            result_df = pd.DataFrame(rows, columns=columns)

                            st.session_state.query_result = result_df
                            st.session_state.result_columns = columns

                            st.session_state.query_history.insert(
                                0,
                                {
                                    "question": st.session_state.last_question,
                                    "sql": edited_sql,
                                    "database": st.session_state.database_name,
                                    "database_type": st.session_state.database_type,
                                },
                            )

                            st.success(
                                f"Query executed successfully! "
                                f"{len(result_df)} rows returned."
                            )

                    except Exception as e:

                        st.error(f"Query Execution Error: {e}")

            # -------------------------------------------------
            # QUERY RESULTS
            # -------------------------------------------------

            if st.session_state.query_result is not None:

                st.divider()

                st.markdown("### 📊 Query Results")

                result_df = st.session_state.query_result

                metric1, metric2 = st.columns(2)

                with metric1:

                    st.metric("Total Rows", len(result_df))

                with metric2:

                    st.metric("Total Columns", len(result_df.columns))

                st.dataframe(result_df, use_container_width=True, hide_index=True)

                # -------------------------------------------------
                # CSV DOWNLOAD
                # -------------------------------------------------

                csv_export_df = result_df.copy()

                for col in csv_export_df.columns:

                    if pd.api.types.is_datetime64_any_dtype(csv_export_df[col]):

                        csv_export_df[col] = csv_export_df[col].dt.strftime(
                            "%Y-%m-%d %H:%M:%S"
                        )

                    else:

                        csv_export_df[col] = csv_export_df[col].apply(
                            lambda value: (
                                value.strftime("%Y-%m-%d %H:%M:%S")
                                if hasattr(value, "strftime")
                                else value
                            )
                        )

                csv_data = csv_export_df.to_csv(index=False).encode("utf-8-sig")

                # EXCEL DOWNLOAD
                excel_buffer = BytesIO()

                with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
                    result_df.to_excel(writer, index=False, sheet_name="Query Results")
                    worksheet = writer.sheets["Query Results"]

                    # Automatically adjust column width
                    for column_cells in worksheet.columns:
                        max_length = 0
                        column_letter = column_cells[0].column_letter

                        for cell in column_cells:
                            if cell.value is not None:
                                max_length = max(max_length, len(str(cell.value)))

                        worksheet.column_dimensions[column_letter].width = (
                            max_length + 4
                        )

                excel_buffer.seek(0)

                st.download_button(
                    "📥 Download Excel",
                    data=excel_buffer,
                    file_name="query_results.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                    use_container_width=True,
                )


# =====================================================
# TABLES & SCHEMA
# =====================================================

elif st.session_state.page == "Tables & Schema":

    st.title("🗄️ Tables & Schema")

    st.caption("Explore your database tables, columns and sample records.")

    if not st.session_state.database_name:

        st.warning("Please connect a database first.")

    else:

        try:

            tables = get_database_tables_for_active_connection()

            if not tables:

                st.warning("No tables found in this database.")

            else:

                st.markdown("### 📋 Available Tables")

                selected_table = st.selectbox(
                    "Select a table", tables, key="schema_table_selector"
                )

                if selected_table:

                    st.divider()

                    st.markdown(f"### 📊 Table: `{selected_table}`")

                    columns = get_table_columns(selected_table)

                    st.markdown("#### Column Information")

                    column_df = pd.DataFrame({"Column Name": columns})

                    st.dataframe(column_df, use_container_width=True, hide_index=True)

                    st.markdown("#### Table Preview")

                    safe_table = quote_identifier(selected_table)

                    preview_rows, preview_columns = run_active_query(
                        f"SELECT * FROM {safe_table} LIMIT 100"
                    )

                    preview_df = pd.DataFrame(preview_rows, columns=preview_columns)

                    st.dataframe(preview_df, use_container_width=True, hide_index=True)

                    st.caption(f"Showing up to 100 records from {selected_table}.")

            st.divider()

            st.markdown("### 🧩 Complete Database Schema")

            schema = get_schema()

            st.code(schema, language="sql")

        except Exception as e:

            st.error(f"Schema Error: {e}")


# =====================================================
# ANALYTICS
# =====================================================

elif st.session_state.page == "Analytics":

    st.title("📊 Data Analytics")

    st.caption("Visualize and explore your database records.")

    if not st.session_state.database_name:

        st.warning("Please connect a database first.")

    else:

        try:

            tables = get_database_tables_for_active_connection()

            if not tables:

                st.warning("No tables available for analytics.")

            else:

                selected_table = st.selectbox(
                    "Select table for analysis", tables, key="analytics_table_selector"
                )

                if selected_table:

                    safe_table = quote_identifier(selected_table)

                    rows, columns = run_active_query(
                        f"SELECT * FROM {safe_table} LIMIT 5000"
                    )

                    analytics_df = pd.DataFrame(rows, columns=columns)

                    st.divider()

                    # DATASET OVERVIEW

                    st.markdown("### 📈 Dataset Overview")

                    numeric_columns = analytics_df.select_dtypes(
                        include="number"
                    ).columns.tolist()

                    categorical_columns = analytics_df.select_dtypes(
                        include=["object", "category", "bool"]
                    ).columns.tolist()

                    measure_columns = [
                        col for col in numeric_columns if "id" not in col.lower()
                    ]

                    col1, col2, col3, col4 = st.columns(4)

                    with col1:
                        st.metric("Total Rows", len(analytics_df))

                    with col2:
                        st.metric("Total Columns", len(analytics_df.columns))

                    with col3:
                        st.metric("Numeric Columns", len(numeric_columns))

                    with col4:
                        st.metric("Categorical Columns", len(categorical_columns))

                    st.divider()

                    # DATA PREVIEW

                    st.markdown("### 🔍 Data Preview")

                    st.dataframe(
                        analytics_df.head(100),
                        use_container_width=True,
                        hide_index=True,
                    )

                    st.divider()

                    # VISUALIZATION

                    st.markdown("### 📊 Create Visualization")

                    if not analytics_df.empty:

                        chart_type = st.selectbox(
                            "Select Chart Type",
                            [
                                "Bar Chart",
                                "Line Chart",
                                "Pie Chart",
                                "Histogram",
                                "Box Plot",
                                "Scatter Plot",
                            ],
                            key="analytics_chart_type",
                        )

                        # BAR CHART

                        if chart_type == "Bar Chart":

                            st.markdown("#### Bar Chart Settings")

                            col1, col2 = st.columns(2)

                            with col1:

                                x_options = (
                                    categorical_columns
                                    if categorical_columns
                                    else analytics_df.columns.tolist()
                                )

                                x_column = st.selectbox(
                                    "Select Category", x_options, key="bar_x"
                                )

                            with col2:

                                aggregation = st.selectbox(
                                    "Select Aggregation",
                                    ["Count", "Sum", "Average", "Maximum", "Minimum"],
                                    key="bar_aggregation",
                                )

                            if aggregation == "Count":

                                chart_df = (
                                    analytics_df.groupby(x_column, dropna=False)
                                    .size()
                                    .reset_index(name="Employee Count")
                                )

                                y_column = "Employee Count"

                            else:

                                if measure_columns:

                                    y_column = st.selectbox(
                                        "Select Numeric Column",
                                        measure_columns,
                                        key="bar_y",
                                    )

                                    grouped = analytics_df.groupby(
                                        x_column, dropna=False
                                    )[y_column]

                                    if aggregation == "Sum":
                                        chart_df = grouped.sum().reset_index()

                                    elif aggregation == "Average":
                                        chart_df = grouped.mean().reset_index()

                                    elif aggregation == "Maximum":
                                        chart_df = grouped.max().reset_index()

                                    else:
                                        chart_df = grouped.min().reset_index()

                                else:

                                    st.info("No suitable numeric columns available.")

                                    chart_df = None

                            if chart_df is not None:

                                fig = px.bar(
                                    chart_df,
                                    x=x_column,
                                    y=y_column,
                                    title=f"{aggregation} by {x_column}",
                                    text_auto=True,
                                )

                                fig.update_layout(
                                    xaxis_title=x_column,
                                    yaxis_title=y_column,
                                    showlegend=False,
                                )

                                st.plotly_chart(fig, use_container_width=True)

                                st.markdown("#### 📋 Chart Data")

                                st.dataframe(
                                    chart_df, use_container_width=True, hide_index=True
                                )

                        # LINE CHART

                        elif chart_type == "Line Chart":

                            if measure_columns:

                                col1, col2 = st.columns(2)

                                with col1:

                                    x_column = st.selectbox(
                                        "Select X-axis",
                                        analytics_df.columns.tolist(),
                                        key="line_x",
                                    )

                                with col2:

                                    y_column = st.selectbox(
                                        "Select Y-axis", measure_columns, key="line_y"
                                    )

                                fig = px.line(
                                    analytics_df,
                                    x=x_column,
                                    y=y_column,
                                    markers=True,
                                    title=f"{y_column} Trend",
                                )

                                st.plotly_chart(fig, use_container_width=True)

                            else:

                                st.info("No suitable numeric columns available.")

                        # PIE CHART

                        elif chart_type == "Pie Chart":

                            if categorical_columns:

                                category_column = st.selectbox(
                                    "Select Category",
                                    categorical_columns,
                                    key="pie_category",
                                )

                                pie_df = (
                                    analytics_df[category_column]
                                    .fillna("Missing")
                                    .value_counts()
                                    .reset_index()
                                )

                                pie_df.columns = [category_column, "Count"]

                                fig = px.pie(
                                    pie_df,
                                    names=category_column,
                                    values="Count",
                                    title=f"Distribution of {category_column}",
                                    hole=0.35,
                                )

                                fig.update_traces(textinfo="label+percent")

                                st.plotly_chart(fig, use_container_width=True)

                                st.markdown("#### 📋 Category Distribution")

                                st.dataframe(
                                    pie_df, use_container_width=True, hide_index=True
                                )

                            else:

                                st.info("No categorical columns available.")

                        # HISTOGRAM

                        elif chart_type == "Histogram":

                            if measure_columns:

                                selected_column = st.selectbox(
                                    "Select Numeric Column",
                                    measure_columns,
                                    key="hist_column",
                                )

                                fig = px.histogram(
                                    analytics_df,
                                    x=selected_column,
                                    nbins=20,
                                    title=f"Distribution of {selected_column}",
                                )

                                st.plotly_chart(fig, use_container_width=True)

                            else:

                                st.info("No suitable numeric columns available.")

                        # BOX PLOT

                        elif chart_type == "Box Plot":

                            if measure_columns:

                                col1, col2 = st.columns(2)

                                with col1:

                                    y_column = st.selectbox(
                                        "Select Numeric Column",
                                        measure_columns,
                                        key="box_y",
                                    )

                                with col2:

                                    group_options = ["None"] + categorical_columns

                                    group_column = st.selectbox(
                                        "Group By", group_options, key="box_group"
                                    )

                                fig = px.box(
                                    analytics_df,
                                    x=(
                                        None if group_column == "None" else group_column
                                    ),
                                    y=y_column,
                                    title=f"Distribution of {y_column}",
                                )

                                st.plotly_chart(fig, use_container_width=True)

                            else:

                                st.info("No suitable numeric columns available.")

                        # SCATTER PLOT

                        elif chart_type == "Scatter Plot":

                            if len(measure_columns) >= 2:

                                col1, col2 = st.columns(2)

                                with col1:

                                    x_column = st.selectbox(
                                        "Select X-axis",
                                        measure_columns,
                                        key="scatter_x",
                                    )

                                with col2:

                                    y_options = [
                                        col
                                        for col in measure_columns
                                        if col != x_column
                                    ]

                                    y_column = st.selectbox(
                                        "Select Y-axis", y_options, key="scatter_y"
                                    )

                                fig = px.scatter(
                                    analytics_df,
                                    x=x_column,
                                    y=y_column,
                                    title=f"{y_column} vs {x_column}",
                                )

                                st.plotly_chart(fig, use_container_width=True)

                            else:

                                st.info(
                                    "Scatter Plot requires at least two suitable numeric columns."
                                )

                    else:

                        st.info("No records available for visualization.")

        except Exception as e:

            st.error(f"Analytics Error: {e}")


# =====================================================
# QUERY HISTORY
# =====================================================

elif st.session_state.page == "Query History":

    st.title("📋 Query History")

    st.caption("Review your previously executed SQL queries.")

    history = st.session_state.query_history

    if not history:

        st.info(
            "No query history available. Execute a query "
            "from SQL Workspace to see it here."
        )

    else:

        st.markdown(f"### Total Executed Queries: {len(history)}")

        if st.button("🗑️ Clear Query History", use_container_width=True):

            st.session_state.query_history = []

            st.rerun()

        st.divider()

        for index, item in enumerate(history):

            with st.expander(f"Query {index + 1}: {item['question']}"):

                st.markdown("**Database:**")

                st.write(item.get("database", "Unknown"))

                st.markdown("**Database Type:**")

                st.write(item.get("database_type", "Unknown"))

                st.markdown("**Question:**")

                st.write(item["question"])

                st.markdown("**SQL Query:**")

                st.code(item["sql"], language="sql")

                if st.button("Use This Query", key=f"use_history_{index}"):

                    st.session_state.page = "SQL Workspace"
                    st.session_state.generated_sql = item["sql"]
                    st.session_state.editable_sql = item["sql"]
                    st.session_state.last_question = item["question"]
                    st.session_state.query_result = None

                    st.rerun()


# =====================================================
# GLOBAL FOOTER
# =====================================================

if st.session_state.page != "Home":

    st.html("""
    <div class="app-footer">

        <h4>🤖 AI SQL Assistant</h4>

        <p>
            Built with Python, Streamlit, SQLite, MySQL and Gemini AI.
            <br>
            Intelligent SQL generation made simple.
        </p>

    </div>
    """)
