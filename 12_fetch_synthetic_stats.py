import json

from pathlib import Path
from datetime import datetime, timedelta, time
from zoneinfo import ZoneInfo
from snapchat_client import SnapchatClient

BASE_DIR = Path(__file__).resolve().parent

client = SnapchatClient()

DAYS = 30

FIELDS = [
    # Core delivery metrics
    "impressions",
    "swipes",
    "spend",

    # Video engagement
    "video_views",
    "quartile_1",
    "quartile_2",
    "quartile_3",
    "view_completion",
    "screen_time_millis",

    # Conversion metrics
    "conversion_purchases",
    "conversion_purchases_value",
    "conversion_add_cart",
    "conversion_page_views",
    "conversion_sign_ups",
    "conversion_start_checkout",
    "conversion_view_content",
    "conversion_add_billing",
    "conversion_searches",
    "conversion_app_opens"
]

with open(
    BASE_DIR / "verified_accounts.json",
    encoding="utf-8"
) as file:
    accounts = json.load(file)

results = []
raw_responses = []

for account in accounts:

    if account["name"] != "Test-Ali Self Service":
        continue

    account_id = account["id"]

    tz = ZoneInfo(account["timezone"])

    end_date = datetime.now(tz).date()
    start_date = end_date - timedelta(days=DAYS)

    start_time = datetime.combine(
        start_date, time.min, tzinfo=tz
    )

    end_time = datetime.combine(
        end_date, time.min, tzinfo=tz
    )

    campaigns = client.get_all(
        f"/adaccounts/{account_id}/campaigns",
        "campaigns",
        "campaign"
    )

    for campaign in campaigns:

        if not campaign["name"].startswith("POC -"):
            continue

        campaign_id = campaign["id"]

        params = {
            "granularity": "DAY",
            "fields": ",".join(FIELDS),
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "test": "true",
            "omit_empty": "false"
        }

        print("\nCampaign:", campaign["name"])

        stats = client.get_all(
            f"/campaigns/{campaign_id}/stats",
            "timeseries_stats",
            "timeseries_stat",
            params=params
        )

        raw_responses.append({
            "campaign_id": campaign_id,
            "is_test_data": True,
            "response": stats
        })

        for stat in stats:

            for entry in stat["timeseries"]:

                results.append({
                    "ad_account_id": account_id,
                    "campaign_id": campaign_id,
                    "campaign_name": campaign["name"],
                    "start_time": entry["start_time"],
                    "end_time": entry["end_time"],
                    **entry["stats"],
                    "is_test_data": True
                })

output_dir = BASE_DIR / "snapchat_test_data"
output_dir.mkdir(exist_ok=True)

with open(
    output_dir / "campaign_daily_stats.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(results, file, indent=4)

with open(
    output_dir / "campaign_daily_stats_raw.json",
    "w",
    encoding="utf-8"
) as file:
    json.dump(raw_responses, file, indent=4)

print("\n" + "=" * 60)
print("SYNTHETIC EXTRACTION SUMMARY")
print("=" * 60)
print("Total Reporting Rows:", len(results))

if results:
    print("\nSample Record:")
    print(json.dumps(results[0], indent=4))