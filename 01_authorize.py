import os
import secrets
import webbrowser

from pathlib import Path
from urllib.parse import urlencode
from dotenv import load_dotenv

load_dotenv(override=True)

state = secrets.token_urlsafe(24)

# Automatically save state for the next script
Path(".oauth_state").write_text(state)

params = {
    "client_id": os.environ["SNAPCHAT_CLIENT_ID"],
    "redirect_uri": os.environ["SNAPCHAT_REDIRECT_URI"],
    "response_type": "code",
    "scope": "snapchat-marketing-api",
    "state": state
}

url = (
    "https://accounts.snapchat.com/login/oauth2/authorize?"
    + urlencode(params)
)

print("Expected state:", state)
print("Authorization URL:", url)

webbrowser.open(url)