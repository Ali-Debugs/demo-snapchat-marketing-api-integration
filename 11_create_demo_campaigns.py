import os
import json
import requests

from pathlib import Path
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env", override=True)

headers = {
    "Authorization": f"Bearer {os.environ['SNAPCHAT_ACCESS_TOKEN']}",
    "Content-Type": "application/json"
}

with open(
    BASE_DIR / "verified_accounts.json",
    encoding="utf-8"
) as file:
    accounts = json.load(file)

# Restrict creation to your demo account
demo_accounts = [
    account for account in accounts
    if account["name"] == "Test-Ali Self Service"
]

if len(demo_accounts) != 1:
    raise ValueError("Could not uniquely identify demo account")

account = demo_accounts[0]
account_id = account["id"]

url = (
    f"https://adsapi.snapchat.com/v1/"
    f"adaccounts/{account_id}/campaigns"
)

start_time = (
    datetime.now(timezone.utc) + timedelta(days=1)
).isoformat()

campaign_names = [
    "POC - Brand Awareness",
    "POC - Product Promotion",
    "POC - Customer Engagement"
]

payload = {
    "campaigns": [
        {
            "name": name,
            "ad_account_id": account_id,
            "status": "PAUSED",
            "start_time": start_time,
            "buy_model": "AUCTION",
            "creation_state": "PUBLISHED",
            "objective_v2_properties": {
                "objective_v2_type": "AWARENESS_AND_ENGAGEMENT"
            }
        }
        for name in campaign_names
    ]
}

print("Demo Account:", account["name"])
print("Campaigns to create:", campaign_names)

confirmation = input("Create paused campaigns? (yes/no): ")

if confirmation.lower() != "yes":
    raise SystemExit("Cancelled")

response = requests.post(
    url,
    headers=headers,
    json=payload,
    timeout=60
)

print("Status Code:", response.status_code)

response.raise_for_status()

result = response.json()

print(json.dumps(result, indent=4))

with open(
    BASE_DIR / "created_campaigns.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(result, file, indent=4)