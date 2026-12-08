import json

from pathlib import Path
from datetime import datetime, timezone
from snapchat_client import SnapchatClient

BASE_DIR = Path(__file__).resolve().parent

OUTPUT_DIR = BASE_DIR / "snapchat_raw_data"

OUTPUT_DIR.mkdir(exist_ok=True)

client = SnapchatClient()

EXTRACTED_AT = datetime.now(
    timezone.utc
).isoformat()


def save_json(name, records):

    path = OUTPUT_DIR / f"{name}.json"

    with open(path, "w", encoding="utf-8") as file:

        json.dump(records, file, indent=4)

    print(f"{name}: {len(records)} records saved")


# 1. Discover organizations and accounts

organizations = client.get_all(
    "/me/organizations",
    "organizations",
    "organization",
    params={"with_ad_accounts": "true"}
)

accounts = {}

for organization in organizations:

    print("\nOrganization:", organization.get("name"))

    for account in organization.get("ad_accounts", []):

        account_id = account["id"]

        accounts[account_id] = {
            **account,
            "_organization_id": organization["id"],
            "_extracted_at": EXTRACTED_AT
        }

        print("Account:", account.get("name"))
        print("Account ID:", account_id)


# 2. Define metadata datasets

datasets = {
    "campaigns": ("campaigns", "campaign"),
    "ad_squads": ("adsquads", "adsquad"),
    "ads": ("ads", "ad"),
    "creatives": ("creatives", "creative")
}

results = {
    name: [] for name in datasets
}

failures = []

verified_accounts = []


# 3. Fetch metadata for each account

for account_id, account in accounts.items():

    print("\n" + "=" * 60)
    print("ACCOUNT:", account.get("name"))
    print("=" * 60)

    try:

        metadata = client.get_all(
            f"/adaccounts/{account_id}",
            "adaccounts",
            "adaccount"
        )

        if not metadata:
            raise RuntimeError("Account metadata missing")

        verified_accounts.extend(metadata)

    except Exception as error:

        failures.append({
            "account_id": account_id,
            "dataset": "ad_account",
            "error": str(error)
        })

        continue

    for name, (collection, entity) in datasets.items():

        try:

            records = client.get_all(
                f"/adaccounts/{account_id}/{collection}",
                collection,
                entity
            )

            for record in records:

                record["_ad_account_id"] = account_id

                record["_organization_id"] = account[
                    "_organization_id"
                ]

                record["_extracted_at"] = EXTRACTED_AT

                results[name].append(record)

            print(name, ":", len(records), "records")

        except Exception as error:

            failures.append({
                "account_id": account_id,
                "dataset": name,
                "error": str(error)
            })

            print("ERROR:", error)


# 4. Save all datasets

save_json("organizations", organizations)

save_json(
    "ad_accounts",
    verified_accounts
)

for name, records in results.items():

    save_json(name, records)

save_json("metadata_failures", failures)


# 5. Print summary

print("\n" + "=" * 60)
print("METADATA EXTRACTION SUMMARY")
print("=" * 60)

print("Organizations:", len(organizations))
print("Discovered Accounts:", len(accounts))
print("Verified Accounts:", len(verified_accounts))

for name, records in results.items():

    print(f"{name}: {len(records)}")

print("Failed Requests:", len(failures))

if failures:
    raise SystemExit(
        "Extraction incomplete. Review metadata_failures.json"
    )