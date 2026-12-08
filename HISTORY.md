# Snapchat Marketing API POC history

## 2026-12-08 — Synthetic campaign reporting baseline

- The earlier live run of `12_fetch_synthetic_stats.py` returned HTTP 200 for all three POC campaigns. It used `GET /campaigns/{campaign_id}/stats` with `granularity=DAY`, `test=true`, and `omit_empty=false`. The reporting window ran from November 8 through December 7 in `America/Los_Angeles`, with December 8 as the exclusive end.
- Checked the saved files under `snapchat_test_data/`. The flattened report contains 90 unique campaign-day rows, 30 per campaign. All 19 requested metrics match the saved raw responses, and every row is marked synthetic. The ad-level report files contain zero rows, so live ad-level reporting remains unverified.
- Snap's reference confirms the metric spelling `conversion_sign_ups`. [Snap Measurement API](https://developers.snap.com/marketing-api/Ads-API/measurement)

## 2026-12-08 — Paused ad squad pilot preview verified

- Added `13_create_pilot_adsquad.py`. It discovers the demo account by name, selects the existing paused brand-awareness auction campaign, and searches all pages of the campaign's ad squads for the pilot name. If a matching pilot exists, the script verifies it by ID before exiting.
- Reviewed the creation parameters and prepared one `PAUSED` `SNAP_ADS` squad with automatic placement, impression optimization, automatic bidding, US targeting, and the documented minimum daily budget of 5,000,000 micro-currency units. The planned start falls within the parent campaign schedule. [Organizations](https://developers.snap.com/marketing-api/Ads-API/organizations#get-all-organizations-with-ad-accounts), [Campaigns](https://developers.snap.com/marketing-api/Ads-API/campaigns#fetch-all-campaigns-under-an-ad-account), [Ad Squads](https://developers.snap.com/marketing-api/Ads-API/ad-squads#create-an-ad-squad)
- Live preview returned HTTP 200 and successful API statuses for `GET /me/organizations?with_ad_accounts=true`, `GET /adaccounts/{account_id}/campaigns`, and `GET /campaigns/{campaign_id}/adsquads`. The script found the intended paused campaign and printed the proposed payload. The preview generated no files.
- All Python sources compiled. Mock responses exercised the preview, confirmation mismatch, pagination, duplicate names, campaign status and schedule checks, a single POST followed by GET, failed subrequests, POST timeouts, and rejection of an active squad on read-back.
- Live creation remains pending. `python 13_create_pilot_adsquad.py` runs the read-only preview. With explicit approval, `python 13_create_pilot_adsquad.py --apply` prompts for the displayed demo account ID, sends one POST, and uses `GET /adsquads/{ad_squad_id}` to confirm the pilot is `PAUSED`. Run one apply at a time. Verify that result before bulk creation or ad squad reporting.
