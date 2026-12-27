from pathlib import Path
import os
import requests
from dotenv import load_dotenv

# Load the local connector's own .env file
ENV_FILE = Path(__file__).resolve().parent / ".env"
load_dotenv(ENV_FILE, override=True)

BROKER_URL = os.getenv("BROKER_URL", "").rstrip("/")
CONNECTION_ID = os.getenv("CONNECTION_ID")
CONNECTOR_TOKEN = os.getenv("CONNECTOR_TOKEN")


def get_headers():
    return {
        "Authorization": f"Bearer {CONNECTOR_TOKEN}",
        "X-Connection-ID": CONNECTION_ID
    }


def fetch_next_query():
    try:
        response = requests.get(
            f"{BROKER_URL}/queries/next",
            headers=get_headers(),
            timeout=15
        )
        response.raise_for_status()
        return response.json()

    except requests.RequestException as error:
        print("Broker communication error:", error)
        return None


def send_query_result(query_id, status, result=None, error=None):
    try:
        response = requests.post(
            f"{BROKER_URL}/queries/{query_id}/result",
            headers=get_headers(),
            json={
                "status": status,
                "result": result,
                "error": error
            },
            timeout=15
        )
        response.raise_for_status()
        return response.json()

    except requests.RequestException as error:
        print("Result submission error:", error)
        return None

def update_connector_database(database_name):

    try:
        response = requests.post(
            f"{BROKER_URL}/pairing/connector/database",
            headers=get_headers(),
            json={"database_name": database_name},
            timeout=15
        )

        response.raise_for_status()

        print("Database information synced with Broker successfully.")

        return True

    except requests.RequestException as error:

        print("Database sync failed:", error)

        return False