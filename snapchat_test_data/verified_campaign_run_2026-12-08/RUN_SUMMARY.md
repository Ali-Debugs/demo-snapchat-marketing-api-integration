# Snapchat synthetic campaign reporting

## December 8, 2026

**Scope.** Fetch and verify synthetic daily reports for the three campaigns in `Test-Ali Self Service`.

**Before the run.** Live discovery returned three paused campaigns, zero ad squads, and zero ads. The workspace already contained an earlier synthetic campaign report.

**Run.** Executed the existing `12_fetch_synthetic_stats.py` with `test=true`, `granularity=DAY`, and `omit_empty=false`. All three report requests returned HTTP 200. The window was November 8 through December 7, inclusive, in `America/Los_Angeles`.

| Campaign | Verified rows | Synthetic impressions |
|---|---:|---:|
| POC - Brand Awareness | 30 | 290,006,850 |
| POC - Customer Engagement | 30 | 317,317,950 |
| POC - Product Promotion | 30 | 489,053,850 |

**Verification.** All 90 campaign-day keys were unique, dates were consecutive for each campaign, and all 19 numeric metrics matched the raw responses. Every row was marked synthetic.

**Outputs.** The [verified daily rows](campaign_daily_stats.json) and [raw report responses](campaign_daily_stats_raw.json) live in this run's directory, which preserves the earlier baseline. Snap returned sample data on read, so the rows are available in these files. [Snap Measurement API](https://developers.snap.com/marketing-api/Ads-API/measurement)
