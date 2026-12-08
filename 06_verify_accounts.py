import os
import json
import requests

from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env", override=True)

headers = {
    "Authorization": f"Bearer {os.environ['SNAPCHAT_ACCESS_TOKEN']}",
    "Accept": "application/json"
}

with open(
    BASE_DIR / "discovered_accounts.json",
    encoding="utf-8"
) as file:
    accounts = json.load(file)

if not accounts:
    raise ValueError("No ad accounts discovered")

verified_accounts = []

for account in accounts:

    account_id = account["ad_account_id"]

    url = (
        f"https://adsapi.snapchat.com/v1/"
        f"adaccounts/{account_id}"
    )

    print("\n" + "=" * 60)
    print("Account Name:", account["ad_account_name"])
    print("Account ID:", account_id)
    print("Request URL:", url)

    response = requests.get(
        url,
        headers=headers,
        timeout=30
    )

    print("Status Code:", response.status_code)

    try:
        result = response.json()
    except ValueError:
        print(response.text)
        continue

    print(json.dumps(result, indent=4))

    if (
        response.status_code == 200
        and result.get("request_status", "").upper() == "SUCCESS"
    ):

        for item in result.get("adaccounts", []):

            if item.get("sub_request_status", "").upper() == "SUCCESS":

                metadata = item["adaccount"]

                if metadata.get("id") == account_id:
                    verified_accounts.append(metadata)
                    print("Account-level access verified")

    else:
        print("Account-level verification failed")

with open(
    BASE_DIR / "verified_accounts.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(verified_accounts, file, indent=4)

print("\n" + "=" * 60)
print("Total Discovered Accounts:", len(accounts))
print("Total Verified Accounts:", len(verified_accounts))