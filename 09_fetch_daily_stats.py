import json
import argparse

from pathlib import Path
from datetime import datetime, timedelta, time, timezone
from zoneinfo import ZoneInfo
from snapchat_client import SnapchatClient

BASE_DIR = Path(__file__).resolve().parent

parser = argparse.ArgumentParser()

parser.add_argument(
    "--test",
    action="store_true",
    help="Fetch synthetic statistics"
)

parser.add_argument(
    "--days",
    type=int,
    default=7
)

args = parser.parse_args()

if not 1 <= args.days <= 31:

    raise ValueError(
        "Days must be between 1 and 31"
    )

METADATA_DIR = BASE_DIR / "snapchat_raw_data"

OUTPUT_DIR = (
    BASE_DIR / "snapchat_test_data"
    if args.test
    else METADATA_DIR
)

OUTPUT_DIR.mkdir(exist_ok=True)

client = SnapchatClient()


# Load dynamically discovered metadata

with open(
    METADATA_DIR / "ads.json",
    encoding="utf-8"
) as file:

    ads = json.load(file)

with open(
    METADATA_DIR / "ad_accounts.json",
    encoding="utf-8"
) as file:

    accounts = {
        account["id"]: account
        for account in json.load(file)
    }


FIELDS = [
    "impressions",
    "swipes",
    "spend"
]

results = []
raw_responses = []
failures = []

EXTRACTED_AT = datetime.now(
    timezone.utc
).isoformat()


for ad in ads:

    ad_id = ad["id"]

    account_id = ad["_ad_account_id"]

    try:

        account = accounts[account_id]

        timezone_name = account["timezone"]

        tz = ZoneInfo(timezone_name)

        # Exclude today's incomplete reporting period

        end_date = datetime.now(tz).date()

        start_date = end_date - timedelta(
            days=args.days
        )

        start_time = datetime.combine(
            start_date,
            time.min,
            tzinfo=tz
        )

        end_time = datetime.combine(
            end_date,
            time.min,
            tzinfo=tz
        )

        params = {
            "granularity": "DAY",
            "fields": ",".join(FIELDS),
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "test": str(args.test).lower(),
            "omit_empty": "false",
            "swipe_up_attribution_window": "28_DAY",
            "view_attribution_window": "1_DAY"
        }

        print("\nFetching Ad:", ad.get("name"))

        stats = client.get_all(
            f"/ads/{ad_id}/stats",
            "timeseries_stats",
            "timeseries_stat",
            params=params
        )

        raw_responses.append({
            "ad_account_id": account_id,
            "ad_id": ad_id,
            "test_data": args.test,
            "response": stats
        })

        for stat in stats:

            if "timeseries" not in stat:
                raise ValueError(
                    "Timeseries missing from response"
                )

            for entry in stat["timeseries"]:

                report_date = datetime.fromisoformat(
                    entry["start_time"].replace(
                        "Z", "+00:00"
                    )
                ).astimezone(tz).date().isoformat()

                row = {
                    "ad_account_id": account_id,
                    "ad_id": ad_id,
                    "report_date": report_date,
                    "start_time": entry["start_time"],
                    "end_time": entry["end_time"],
                    "currency": account.get("currency"),
                    "timezone": timezone_name,
                    **entry["stats"],
                    "is_test_data": args.test,
                    "_extracted_at": EXTRACTED_AT
                }

                results.append(row)

    except Exception as error:

        failures.append({
            "ad_id": ad_id,
            "account_id": account_id,
            "error": str(error)
        })

        print("ERROR:", error)


# Save extraction outputs

outputs = {
    "ad_daily_stats": results,
    "ad_daily_stats_raw": raw_responses,
    "reporting_failures": failures
}

for name, records in outputs.items():

    path = OUTPUT_DIR / f"{name}.json"

    with open(path, "w", encoding="utf-8") as file:

        json.dump(records, file, indent=4)


print("\n" + "=" * 60)
print("REPORTING EXTRACTION SUMMARY")
print("=" * 60)

print("Ads discovered:", len(ads))
print("Reporting rows:", len(results))
print("Failed requests:", len(failures))
print("Synthetic data:", args.test)

if not ads:

    print(
        "No ads exist. Reporting access "
        "has not been tested."
    )

    raise SystemExit(1)

if failures:

    raise SystemExit(
        "Reporting extraction incomplete"
    )