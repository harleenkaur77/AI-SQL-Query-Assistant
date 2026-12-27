import os
import requests
import mysql.connector
from dotenv import load_dotenv, set_key

ENV_FILE = os.path.join(os.path.dirname(__file__), ".env")

load_dotenv(ENV_FILE, override=True)

BROKER_URL = os.getenv("BROKER_URL", "").rstrip("/")


def configure_database():

    print("\n===== MySQL Database Configuration =====")

    try:
        print("MySQL user being used:", os.getenv("MYSQL_USER"))

        connection = mysql.connector.connect(
            host=os.getenv("MYSQL_HOST", "localhost"),
            port=int(os.getenv("MYSQL_PORT", "3306")),
            user=os.getenv("MYSQL_USER"),
            password=os.getenv("MYSQL_PASSWORD"),
            connection_timeout=10
        )

        cursor = connection.cursor()
        cursor.execute("SHOW DATABASES")

        system_databases = {
            "information_schema",
            "mysql",
            "performance_schema",
            "sys"
        }

        databases = [
            row[0] for row in cursor.fetchall()
            if row[0] not in system_databases
        ]

        cursor.close()
        connection.close()

        if not databases:
            print("No accessible databases found.")
            return False

        print("\nAvailable Databases:")

        for index, database in enumerate(databases, start=1):
            print(f"{index}. {database}")

        choice = input("\nSelect database number: ").strip()

        if not choice.isdigit():
            print("Invalid selection.")
            return False

        choice = int(choice)

        if choice < 1 or choice > len(databases):
            print("Invalid database number.")
            return False

        database_name = databases[choice - 1]

        set_key(ENV_FILE, "MYSQL_DATABASE", database_name)
        os.environ["MYSQL_DATABASE"] = database_name

        print(f"\nDatabase selected: {database_name}")

        return True

    except mysql.connector.Error as error:
        print("Database configuration failed:", error)
        return False


def pair_connector():

    if not BROKER_URL:
        print("Error: BROKER_URL is missing in .env")
        return

    pairing_code = input("Enter your pairing code: ").strip()

    if not pairing_code:
        print("Pairing code cannot be empty.")
        return

    try:
        response = requests.post(
            f"{BROKER_URL}/pairing/claim",
            json={"pairing_code": pairing_code},
            timeout=15
        )

        if response.status_code != 200:
            print("Pairing failed:", response.text)
            return

        data = response.json()

        connection_id = data["connection_id"]
        connector_token = data["connector_token"]

        set_key(ENV_FILE, "CONNECTION_ID", connection_id)
        set_key(ENV_FILE, "CONNECTOR_TOKEN", connector_token)

        database_name = os.getenv("MYSQL_DATABASE")

        if not database_name:
            print("Error: MYSQL_DATABASE is missing.")
            return

        from local_connector.broker_client import update_connector_database

        if not update_connector_database(database_name):
           print("Warning: Database information could not be synced.")

        print("\nConnector paired successfully!")
        print("Connection ID saved securely.")
        print("Connector token saved in local .env file.")


    except requests.RequestException as error:
        print("Broker connection error:", error)


if __name__ == "__main__":

    if configure_database():
        pair_connector()