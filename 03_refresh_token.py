import os
import requests

from pathlib import Path
from dotenv import load_dotenv, set_key

ENV_FILE = Path(__file__).resolve().parent / ".env"

load_dotenv(ENV_FILE, override=True)

url = "https://accounts.snapchat.com/login/oauth2/access_token"

payload = {
    "grant_type": "refresh_token",
    "client_id": os.environ["SNAPCHAT_CLIENT_ID"],
    "client_secret": os.environ["SNAPCHAT_CLIENT_SECRET"],
    "refresh_token": os.environ["SNAPCHAT_REFRESH_TOKEN"]
}

response = requests.post(
    url,
    data=payload,
    timeout=30
)

print("Status Code:", response.status_code)

if response.status_code != 200:
    print(response.text)
    response.raise_for_status()

tokens = response.json()

set_key(
    str(ENV_FILE),
    "SNAPCHAT_ACCESS_TOKEN",
    tokens["access_token"]
)

if tokens.get("refresh_token"):
    set_key(
        str(ENV_FILE),
        "SNAPCHAT_REFRESH_TOKEN",
        tokens["refresh_token"]
    )

print("Access token refreshed successfully")
print("Expires in:", tokens.get("expires_in"), "seconds")