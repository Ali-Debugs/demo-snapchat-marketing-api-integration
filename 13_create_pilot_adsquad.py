import argparse
import json
import os
from datetime import datetime, timedelta, timezone

import requests

from snapchat_client import SnapchatClient


DEMO_ACCOUNT_NAME = "Test-Ali Self Service"
CAMPAIGN_NAME = "POC - Brand Awareness"
PILOT_NAME = "POC - Brand Awareness - Pilot Ad Squad"


def get_demo_campaign(client):
    organizations = client.get_all(
        "/me/organizations", "organizations", "organization",
        params={"with_ad_accounts": "true"},
    )
    accounts = {
        account["id"]: account
        for organization in organizations
        for account in organization.get("ad_accounts", [])
        if account.get("name") == DEMO_ACCOUNT_NAME
    }
    if len(accounts) != 1:
        raise RuntimeError("Could not uniquely identify the demo ad account")
    account_id, account = next(iter(accounts.items()))

    campaigns = client.get_all(
        f"/adaccounts/{account_id}/campaigns", "campaigns", "campaign",
    )
    matches = [campaign for campaign in campaigns if campaign.get("name") == CAMPAIGN_NAME]
    if len(matches) != 1:
        raise RuntimeError("Could not uniquely identify the POC campaign")
    campaign = matches[0]
    if (
        campaign.get("ad_account_id") != account_id
        or campaign.get("status") != "PAUSED"
        or campaign.get("buy_model") != "AUCTION"
        or campaign.get("objective") != "BRAND_AWARENESS"
    ):
        raise RuntimeError("Expected a paused brand-awareness auction campaign in the demo account")
    return account, campaign


def pilot_payload(campaign):
    start_time = datetime.now(timezone.utc) + timedelta(hours=1)
    if campaign.get("start_time"):
        campaign_start = datetime.fromisoformat(campaign["start_time"].replace("Z", "+00:00"))
        start_time = max(start_time, campaign_start)
    squad = {
        "campaign_id": campaign["id"],
        "name": PILOT_NAME,
        "status": "PAUSED",
        "type": "SNAP_ADS",
        "placement_v2": {"config": "AUTOMATIC"},
        "optimization_goal": "IMPRESSIONS",
        "billing_event": "IMPRESSION",
        "bid_strategy": "AUTO_BID",
        "daily_budget_micro": 5_000_000,
        "delivery_constraint": "DAILY_BUDGET",
        "conversion_window": "SWIPE_28DAY_VIEW_1DAY",
        "targeting": {"geos": [{"country_code": "us"}]},
        "start_time": start_time.isoformat(timespec="milliseconds"),
    }
    if campaign.get("end_time"):
        campaign_end = datetime.fromisoformat(campaign["end_time"].replace("Z", "+00:00"))
        if start_time >= campaign_end:
            raise RuntimeError("The planned start falls outside the campaign schedule")
        squad["end_time"] = campaign["end_time"]
    return {"adsquads": [squad]}


def verify_pilot(client, squad, campaign_id):
    records = client.get_all(f"/adsquads/{squad['id']}", "adsquads", "adsquad")
    if len(records) != 1:
        raise RuntimeError("Expected one ad squad in the verification response")
    record = records[0]
    if (
        record.get("id") != squad["id"]
        or record.get("campaign_id") != campaign_id
        or record.get("name") != PILOT_NAME
        or record.get("status") != "PAUSED"
    ):
        raise RuntimeError("Ad squad read-back did not match the expected paused pilot")
    print(f"Verified PAUSED pilot ad squad {record['id']}")


def create_pilot(client, endpoint, payload):
    retry_message = "Check the campaign for the pilot before attempting another create."
    try:
        response = client.session.post(
            client.BASE_URL + endpoint, json=payload, timeout=60, allow_redirects=False,
        )
    except requests.RequestException as error:
        raise RuntimeError(f"Pilot POST outcome is unknown. {retry_message}") from error

    print(f"POST {endpoint} -> {response.status_code}")
    if not 200 <= response.status_code < 300:
        raise RuntimeError(f"Pilot POST failed with HTTP {response.status_code}. {retry_message}")
    try:
        result = response.json()
    except ValueError as error:
        raise RuntimeError(f"Pilot POST returned non-JSON. {retry_message}") from error

    records = result.get("adsquads") if isinstance(result, dict) else None
    if (
        not isinstance(records, list)
        or len(records) != 1
        or str(result.get("request_status")).upper() != "SUCCESS"
        or not isinstance(records[0], dict)
        or str(records[0].get("sub_request_status")).upper() != "SUCCESS"
    ):
        raise RuntimeError(f"Snap did not confirm a successful pilot creation. {retry_message}")
    squad = records[0].get("adsquad")
    if not isinstance(squad, dict) or not squad.get("id"):
        raise RuntimeError(f"Snap omitted the created pilot ID. {retry_message}")
    for warning in records[0].get("sub_request_warnings") or []:
        print(f"Snap warning code {warning.get('code', 'unknown')}")
    return squad


def main():
    parser = argparse.ArgumentParser(description="Preview or create one paused Snapchat ad squad.")
    parser.add_argument("--apply", action="store_true", help="Prompt for confirmation before creating.")
    args = parser.parse_args()

    if not os.getenv("SNAPCHAT_ACCESS_TOKEN", "").strip():
        parser.exit(1, "SNAPCHAT_ACCESS_TOKEN is missing from the local configuration.\n")

    client = SnapchatClient()
    account, campaign = get_demo_campaign(client)
    campaign_id = campaign["id"]
    endpoint = f"/campaigns/{campaign_id}/adsquads"
    print(f"Demo account {account['name']} ({account['id']}, {account['currency']})")
    print(f"Campaign {campaign['name']} ({campaign_id}) is PAUSED")

    squads = client.get_all(endpoint, "adsquads", "adsquad")
    matches = [squad for squad in squads if squad.get("name") == PILOT_NAME]
    if len(matches) > 1:
        raise RuntimeError("Multiple ad squads already use the pilot name")
    if matches:
        verify_pilot(client, matches[0], campaign_id)
        return

    payload = pilot_payload(campaign)
    print(json.dumps(payload, indent=4))
    if not args.apply:
        print("Preview complete. Use --apply to confirm creation.")
        return
    if input("Type the displayed demo account ID to create one paused ad squad: ").strip() != account["id"]:
        parser.exit(1, "Confirmation did not match. Creation cancelled.\n")

    squad = create_pilot(client, endpoint, payload)
    verify_pilot(client, squad, campaign_id)


if __name__ == "__main__":
    main()
