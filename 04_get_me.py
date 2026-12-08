import os
import json
import requests

from pathlib import Path
from dotenv import load_dotenv

ENV_FILE = Path(__file__).resolve().parent / ".env"

load_dotenv(ENV_FILE, override=True)

url = "https://adsapi.snapchat.com/v1/me"

headers = {
    "Authorization": f"Bearer {os.environ['SNAPCHAT_ACCESS_TOKEN']}",
    "Accept": "application/json"
}

response = requests.get(
    url,
    headers=headers,
    timeout=30
)

print("Request URL:", url)
print("Status Code:", response.status_code)

try:
    print(json.dumps(response.json(), indent=4))
except ValueError:
    print(response.text)

response.raise_for_status()