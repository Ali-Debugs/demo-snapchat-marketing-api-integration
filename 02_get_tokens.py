import os
import requests

from pathlib import Path
from urllib.parse import urlparse, parse_qs
from dotenv import load_dotenv, set_key

BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"
STATE_FILE = BASE_DIR / ".oauth_state"

load_dotenv(ENV_FILE, override=True)

callback_url = input("Enter full callback URL: ").strip()

params = parse_qs(urlparse(callback_url).query)

if "error" in params:
    raise ValueError(f"Authorization failed: {params['error']}")

expected_state = STATE_FILE.read_text().strip()
returned_state = params.get("state", [""])[0]

if not returned_state or returned_state != expected_state:
    raise ValueError("OAuth state mismatch")

code = params.get("code", [""])[0]

if not code:
    raise ValueError("Authorization code is missing")

url = "https://accounts.snapchat.com/login/oauth2/access_token"

payload = {
    "grant_type": "authorization_code",
    "client_id": os.environ["SNAPCHAT_CLIENT_ID"],
    "client_secret": os.environ["SNAPCHAT_CLIENT_SECRET"],
    "redirect_uri": os.environ["SNAPCHAT_REDIRECT_URI"],
    "code": code
}

response = requests.post(
    url,
    data=payload,
    timeout=30
)

print("Status Code:", response.status_code)

if response.status_code != 200:
    print("Token exchange failed")
    print(response.text)
    response.raise_for_status()

tokens = response.json()

set_key(
    str(ENV_FILE),
    "SNAPCHAT_ACCESS_TOKEN",
    tokens["access_token"]
)

set_key(
    str(ENV_FILE),
    "SNAPCHAT_REFRESH_TOKEN",
    tokens["refresh_token"]
)

STATE_FILE.unlink(missing_ok=True)

print("Authentication successful")
print("Access token saved to .env")
print("Refresh token saved to .env")
print("Token type:", tokens.get("token_type"))
print("Expires in:", tokens.get("expires_in"), "seconds")