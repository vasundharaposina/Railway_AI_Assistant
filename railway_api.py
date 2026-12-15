import os
import requests
from dotenv import load_dotenv
from pathlib import Path

env_path = Path(__file__).resolve().parent / ".env"
load_dotenv(dotenv_path=env_path, override=True)

BASE_URL = "https://api.railradar.in"


def fetch_data(endpoint):
    api_key = os.getenv("RAILWAY_API_KEY")

    if not api_key:
        raise ValueError("Railway API key is missing")

    headers = {
        "Authorization": f"Bearer {api_key}"
    }

    response = requests.get(
        BASE_URL + endpoint,
        headers=headers,
        timeout=30
    )

    response.raise_for_status()
    return response.json()


def live_status(train_number):
    return fetch_data(
        f"/v1/trains/{train_number}/live"
    )


def train_schedule(train_number):
    return fetch_data(
        f"/v1/trains/{train_number}"
    )


def between_stations(source, destination):
    return fetch_data(
        f"/v1/trains/between/{source}/{destination}"
    )