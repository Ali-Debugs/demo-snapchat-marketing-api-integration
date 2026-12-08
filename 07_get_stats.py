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
    BASE_DIR / "verified_accounts.json",
    encoding="utf-8"
) as file:
    accounts = json.load(file)

if not accounts:
    raise ValueError("No verified ad accounts found")

results = []

for account in accounts:

    account_id = account["id"]

    url = (
        f"https://adsapi.snapchat.com/v1/"
        f"adaccounts/{account_id}/stats"
    )

    params = {
        "granularity": "TOTAL",
        "fields": "spend"
    }

    response = requests.get(
        url,
        headers=headers,
        params=params,
        timeout=60
    )

    print("\n" + "=" * 60)
    print("Account Name:", account.get("name"))
    print("Account ID:", account_id)
    print("Request URL:", response.url)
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

        results.append({
            "ad_account_id": account_id,
            "ad_account_name": account.get("name"),
            "stats": result
        })

        print("Reporting request successful")

    else:
        print("Reporting request failed")

with open(
    BASE_DIR / "account_stats.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(results, file, indent=4)

print("\nReporting results saved to account_stats.json")