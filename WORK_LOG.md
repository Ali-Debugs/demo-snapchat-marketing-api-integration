# Snapchat Marketing API extraction reference

Updated December 8, 2026

## Data model

An OAuth token gives the script access to organizations and ad accounts. An ad account contains campaigns, each campaign can contain ad squads, and each ad squad can contain ads. Creatives are listed at the ad-account level. The three IDs used in the verified run were campaign IDs resolved live from `Test-Ali Self Service`. The account returned three paused campaigns, zero ad squads, and zero ads.

Metadata calls identify entities. Stats calls return performance for a specified entity and reporting window. For this run, `test=true` told Snap to return synthetic performance. The request was a GET and the sample data was saved locally. [Campaigns](https://developers.snap.com/marketing-api/Ads-API/campaigns) · [Ad Squads](https://developers.snap.com/marketing-api/Ads-API/ad-squads) · [Measurement](https://developers.snap.com/marketing-api/Ads-API/measurement)

## API endpoints in the project

Ads API paths below are relative to `https://adsapi.snapchat.com/v1`. The client sends a bearer access token from the project's `.env` and asks for JSON. OAuth endpoints use their own host. [Authentication](https://developers.snap.com/marketing-api/Ads-API/authentication)

| Request | What Python sends and reads | Evidence |
|---|---|---|
| `GET https://accounts.snapchat.com/login/oauth2/authorize` | `01_authorize.py` builds a browser URL with `client_id`, `redirect_uri`, `response_type=code`, `scope=snapchat-marketing-api`, and `state`. | Earlier OAuth setup succeeded. |
| `POST https://accounts.snapchat.com/login/oauth2/access_token` | `02_get_tokens.py` checks callback state and exchanges the code with a form-encoded `grant_type=authorization_code` request. `03_refresh_token.py` posts `grant_type=refresh_token` with the refresh token and client credentials. It saves the new access token and persists a rotated refresh token if returned. | Earlier code exchange succeeded. The verified campaign run used the existing access token. |
| `GET /me` | `04_get_me.py` checks the authenticated user. | Script exists. The verified campaign run did not call it. |
| `GET /me/organizations?with_ad_accounts=true` | Follows `organizations[].organization.ad_accounts[]` to get account IDs, names, and timezones. The run selected the unique demo-account match. | Live HTTP 200. |
| `GET /adaccounts/{account_id}` | Reads `adaccounts[].adaccount` for account metadata. `06_verify_accounts.py` checks the returned ID and saves verified records to `verified_accounts.json`. | Earlier account access succeeded. |
| `GET /adaccounts/{account_id}/campaigns` | Reads `campaigns[].campaign`. The report script selects names beginning with `POC -` and uses each returned `id` in the stats URL. | Live HTTP 200 with three paused campaigns in the demo account. |
| `GET /adaccounts/{account_id}/adsquads` and `GET /adaccounts/{account_id}/ads` | Read `adsquads[].adsquad` and `ads[].ad` for child inventory. | Both returned HTTP 200 and empty lists for the demo account. |
| `GET /adaccounts/{account_id}/creatives` | `08_fetch_metadata.py` reads `creatives[].creative` and adds account, organization, and extraction metadata before saving. | Implemented in the metadata script. Outside the verified campaign run. |
| `GET /adaccounts/{account_id}/stats` | `07_get_stats.py` requests `granularity=TOTAL&fields=spend` and saves responses to `account_stats.json`. | Spend-only reporting succeeded in the earlier POC. |
| `GET /campaigns/{campaign_id}/stats` | `12_fetch_synthetic_stats.py` requests one daily time series per campaign for the same reporting window. | All three live requests returned HTTP 200 with 30 rows per campaign. |
| `GET /adsquads/{adsquad_id}/stats` | Snap's endpoint for ad squad performance. | Documented. No ad squad stats extraction is implemented or verified here. |
| `GET /ads/{ad_id}/stats` | `09_fetch_daily_stats.py` reads the saved ad/account metadata and requests impressions, swipes, and spend. The code uses daily granularity with a 28-day swipe and 1-day view attribution window. | Implemented. The demo account had no ads to report on, so the request and attribution settings remain unverified in this POC. |

[Organizations](https://developers.snap.com/marketing-api/Ads-API/organizations) · [Ad Accounts](https://developers.snap.com/marketing-api/Ads-API/ad-accounts) · [Ads](https://developers.snap.com/marketing-api/Ads-API/ads) · [Creatives](https://developers.snap.com/marketing-api/Ads-API/creatives) · [Measurement](https://developers.snap.com/marketing-api/Ads-API/measurement)

Demo setup used `POST /adaccounts/{account_id}/campaigns` to create the three paused campaigns in the earlier POC. The ad squad pilot used `GET /campaigns/{campaign_id}/adsquads` during its live preview. The pilot code prepares `POST /campaigns/{campaign_id}/adsquads` and a read-back using `GET /adsquads/{adsquad_id}`. Those two pilot steps were tested with mock responses. [Campaigns](https://developers.snap.com/marketing-api/Ads-API/campaigns) · [Ad Squads](https://developers.snap.com/marketing-api/Ads-API/ad-squads)

## Exact campaign reporting request

```http
GET /v1/campaigns/{campaign_id}/stats
```

| Query parameter | Value in the verified run | Purpose |
|---|---|---|
| `granularity` | `DAY` | Request one interval per day. |
| `start_time` | `2026-11-08T00:00:00-08:00` | Start at midnight in the account's timezone. |
| `end_time` | `2026-12-08T00:00:00-08:00` | Stop before the current local day. The end is exclusive. |
| `fields` | 19 comma-separated metric names | Control which metrics Snap returns inside each day's `stats` object. |
| `test` | `true` | Get synthetic sample values. |
| `omit_empty` | `false` | Keep otherwise empty intervals in the response when Snap returns them. |

The script computes these dates dynamically using the account's `America/Los_Angeles` timezone. It uses today's local midnight as the exclusive end and subtracts 30 calendar days for the start. The campaign request leaves attribution parameters at Snap's defaults. [Measurement](https://developers.snap.com/marketing-api/Ads-API/measurement)

**Metrics accepted by the live endpoint**

- Delivery and spend — `impressions`, `swipes`, `spend`
- Video and engagement — `video_views`, `quartile_1`, `quartile_2`, `quartile_3`, `view_completion`, `screen_time_millis`
- Conversions — `conversion_purchases`, `conversion_purchases_value`, `conversion_add_cart`, `conversion_page_views`, `conversion_sign_ups`, `conversion_start_checkout`, `conversion_view_content`, `conversion_add_billing`, `conversion_searches`, `conversion_app_opens`

An earlier request returned HTTP 400 / E1004 for `conversion_signups`. The successful request used `conversion_sign_ups`. The script preserves the integers Snap returns. `spend` is in micro-currency units, so `1_000_000` represents one currency unit, or USD 1 for this account. Purchase-value scaling was outside this verification. [Measurement](https://developers.snap.com/marketing-api/Ads-API/measurement)

## How the extraction code builds a row

1. [`SnapchatClient.get()`](snapchat_client.py) sends a GET with a 60-second timeout and redirects disabled. It requires HTTP 200 and top-level `request_status=SUCCESS`. For HTTP 429, 500, 502, 503, and 504, it makes up to five attempts, using a numeric `Retry-After` header when present and exponential backoff otherwise.
2. [`SnapchatClient.get_all()`](snapchat_client.py) checks each item's `sub_request_status`, unwraps the named entity, and follows `paging.next_link` until no next page remains. It accepts only HTTPS on the Snap API host, detects repeated links, and sends the original query parameters on the first page only.
3. [`12_fetch_synthetic_stats.py`](12_fetch_synthetic_stats.py) receives the unwrapped time series and iterates over `timeseries_stats[].timeseries_stat.timeseries[]`. For each day it copies `start_time` and `end_time`, expands the keys of `stats` into columns, and attaches the discovered account ID, campaign ID, campaign name, and `is_test_data=true`.
4. The report's grain is **one campaign per reporting day**. The verification compared each row with its source using `(campaign_id, start_time, end_time)`. All 90 keys were unique, the 30 intervals per campaign were consecutive, and every value across the 19 requested metrics matched the corresponding raw reporting record.

For example, a response item shaped like `timeseries[].stats = {"impressions": 100, "swipes": 4}` becomes one JSON row with `impressions: 100` and `swipes: 4` beside the campaign identifiers and timestamps. The values here illustrate the transformation.

## Output files and implementation limits

- [Flattened campaign rows](snapchat_test_data/verified_campaign_run_2026-12-08/campaign_daily_stats.json) contains 90 daily records ready to inspect.
- [Raw campaign reporting records](snapchat_test_data/verified_campaign_run_2026-12-08/campaign_daily_stats_raw.json) preserves the nested time series grouped by campaign after the shared client removes the top-level response envelope and item wrappers.
- [Run summary](snapchat_test_data/verified_campaign_run_2026-12-08/RUN_SUMMARY.md) records the observed counts and checks for the verified run. A normal run of `12_fetch_synthetic_stats.py` writes both files directly under `snapchat_test_data/`. The verified run used a separate subdirectory to preserve the earlier results.
- [`10_run_pipeline.py`](10_run_pipeline.py) refreshes credentials, runs metadata extraction, and invokes **ad-level** reporting. Script `08` writes entity metadata and `metadata_failures.json` under `snapchat_raw_data/`. Script `09` reads that metadata and saves ad results and `reporting_failures.json` under `snapchat_test_data/` with `--test`, or `snapchat_raw_data/` otherwise. The verified campaign report ran through script `12`.
- The shared client retries the listed HTTP statuses. A network exception or HTTP 401 fails the current request. Token refresh is a separate script. The duplicate-key, coverage, and raw-to-flat checks were run as verification for this milestone. They are outside the standalone campaign script.
