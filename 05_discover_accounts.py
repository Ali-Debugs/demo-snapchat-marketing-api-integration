import os
import json
import requests

from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env", override=True)

url = "https://adsapi.snapchat.com/v1/me/organizations"

headers = {
    "Authorization": f"Bearer {os.environ['SNAPCHAT_ACCESS_TOKEN']}",
    "Accept": "application/json"
}

params = {
    "with_ad_accounts": "true"
}

response = requests.get(
    url,
    headers=headers,
    params=params,
    timeout=30
)

print("Request URL:", response.url)
print("Status Code:", response.status_code)

response.raise_for_status()

result = response.json()

print(json.dumps(result, indent=4))

if result.get("request_status", "").upper() != "SUCCESS":
    raise RuntimeError("Organization discovery failed")

organizations = result.get("organizations", [])
discovered_accounts = []

print("\nOrganizations Found:", len(organizations))

for item in organizations:

    if item.get("sub_request_status", "").upper() != "SUCCESS":
        print("Organization retrieval failed:", item)
        continue

    organization = item["organization"]

    organization_id = organization["id"]
    organization_name = organization.get("name")

    print("\n" + "=" * 60)
    print("Organization Name:", organization_name)
    print("Organization ID:", organization_id)

    ad_accounts = organization.get("ad_accounts", [])

    print("Ad Accounts Found:", len(ad_accounts))

    for account in ad_accounts:

        print("\nAd Account Name:", account.get("name"))
        print("Ad Account ID:", account["id"])
        print("Status:", account.get("status"))
        print("Currency:", account.get("currency"))
        print("Timezone:", account.get("timezone"))

        discovered_accounts.append({
            "organization_id": organization_id,
            "organization_name": organization_name,
            "ad_account_id": account["id"],
            "ad_account_name": account.get("name"),
            "currency": account.get("currency"),
            "timezone": account.get("timezone"),
            "status": account.get("status"),
            "roles": account.get("roles", [])
        })

# Save original API response
with open(
    BASE_DIR / "organizations_raw.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(result, file, indent=4)

# Save extracted account IDs and metadata
with open(
    BASE_DIR / "discovered_accounts.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(discovered_accounts, file, indent=4)

print("\n" + "=" * 60)
print("Total Organizations:", len(organizations))
print("Total Ad Accounts:", len(discovered_accounts))
print("Accounts saved to discovered_accounts.json")