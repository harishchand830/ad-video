# External APIs

**N9: nothing in this file may be written from memory.** No model ID, no quota, no price,
no field list is recorded here unless it is traceable to a source, and every entry carries
the date it was checked.

Two kinds of entry appear below:

- **From the board** — recorded in `docs/architecture.md` §A2/§A3, where the heading says
  "verified against docs". The board does not record *when*, so every such value is
  marked **undated** and must be re-checked and dated before code depends on it. It is
  traceable, which is better than invented, and not yet verified, which is worse than
  dated.
- **Unverified** — `—`. Not known. Do not code against it.

A row is only "verified" when it carries a date and a URL.

## How to fill a section

1. Open the provider's live reference page.
2. Record the exact endpoint, the fields we read, the rate limit, the quota, the unit
   price, the auth mechanism and the geographic coverage.
3. Record the **date checked** and the page URL.
4. If a value is not on the page, write `unknown — asked <who> on <date>`. Never a
   plausible number.

---

## Vertex AI — generation, vision, embeddings (F3)

| Field | Value | Status |
|---|---|---|
| Date checked | — | |
| Generation model ID | — | config `VERTEX_GENERATION_MODEL_ID`, ships unset |
| Vision model ID | — | config `VERTEX_VISION_MODEL_ID`, ships unset |
| Embedding model ID | — | config `VERTEX_EMBEDDING_MODEL_ID`, ships unset |
| Region | — | config `VERTEX_LOCATION` |
| Structured output mechanism | — | |
| Price per 1M input / output tokens | — | |
| Rate limit / quota | — | |

**To verify:** list the model catalog available to *our* project and region — it differs by
both. Record what the call returned, with the date. Do not copy a model ID from a blog
post, from `BOOTSTRAP.md`, or from a model's own recollection. `llm/client.py` reads these
from config and fails loudly when they are unset.

## Meta Ad Library API — `/ads_archive` (F9 competitor lane, F10 connector)

**From the board (undated):**

- Free. Requires ID verification and a dev app; access has taken ~2 weeks.
- All ads: `id`, `ad_creation_time`, `ad_delivery_start_time`, `ad_delivery_stop_time`,
  `ad_snapshot_url`, `page_id`, `page_name`, `ad_creative_bodies` / `link_titles` /
  `captions` / `descriptions`, `publisher_platforms`, `languages`,
  `total_reach_by_location`.
- EU/UK only: `eu_total_reach`, `target_ages`, `target_gender`, `target_locations`,
  `age_country_gender_reach_breakdown`.
- Political only: `spend`, `impressions`, `demographic_distribution`.
- Params: `search_terms` | `search_page_ids`, `ad_reached_countries` (required),
  `ad_active_status`, `ad_delivery_date_min/max`, `media_type`.
- **`ad_type=ALL` returns EU/UK only → no India commercial ads.**

**Date checked: —.** Re-check the field list and the coverage claim before F9, since both
decide what the competitor lane can promise.

## Instagram Graph — `business_discovery` (F9 creator lane)

**From the board (undated):** free; needs an IG professional account and a token.
Account: `followers_count`, `media_count`, `id`. Media: `id`, `caption`, `media_type`,
`media_url`, `permalink`, `timestamp`, `like_count`, `comments_count`, `view_count`.
Caveats: `view_count` mixes paid and organic; no age-gated accounts; `media_url` is dropped
for licensed-audio, flagged or download-disabled reels; the returned media object cannot be
fetched directly. Noted on the board as the usable India route for competitor and creator
*organic* content.

Hashtag search is **not** a research corpus: 30 unique hashtags per rolling 7 days per
account, App Review and business verification required, public professional accounts only.

**Date checked: —.**

## YouTube Data API v3 (F9 audience + creator lanes)

**From the board (undated):** free, 10,000 units/day, covers India fully. `search.list`
1 unit **but capped at 100 calls/day — this is the bottleneck**; `videos.list` 1 unit;
`commentThreads.list` 1 unit (so comment mining is cheap); `channels.list` 1 unit;
`playlistItems.list` 1 unit; `captions.list` 50 units. Quota resets midnight Pacific.

The 100-calls/day `search.list` cap, not the unit budget, is what the audience and creator
lanes must be designed around. Auth: API key (`SECRET_NAME_YOUTUBE_API_KEY`).

**Date checked: —.**

## BigQuery — `bigquery-public-data.google_trends` (F9 trend lane)

**From the board (undated):** free up to 1 TB/month. `international_top_terms` and
international top-rising. ~50 countries, ISO country plus ISO-3166-2 region. Columns:
`refresh_date`, `country_code`, `region_name`, `term`, `rank`, `score`. Daily refresh,
5-year backfill per term. **Partitions expire after 30 days** — we must snapshot into
`ext_trend_signals` or the history is lost.

**Date checked: —.**

## BigQuery — `google_ads_transparency_center` (F9 competitor lane)

**From the board (undated):** free. `creative_stats` and `removed_creative_stats`:
advertiser, `creative_id`, format, ad page link, first/last shown date, impression ranges,
targeting approach, topic, paid-by. Impression ranges are EEA + Turkey only, from
2023-03-01. No headlines, descriptions, landing pages, images or video. Ads shown only in
India do not appear.

**Date checked: —.** Also record the current BigQuery on-demand bytes-scanned rate.

## TikTok Commercial Content API

**From the board (undated):** free with scope `research.adlib.basic` and an approved
research project. `POST /v2/research/adlib/ad/query/`. Returns `ad.id`,
`first_shown_date`, `last_shown_date`, `status`, `videos[].url`, `image_urls`,
`reach.unique_users_seen` (bucketed), `advertiser.business_id` / `business_name` /
`paid_for_by`. Filters: `ad_published_date_range` (required, min ≤ 1 year),
`country_code_list`, `ad_type`, `ad_status`, `ad_reach`, `ages`, `gender`.
`max_count` = 10 per page. EU/DSA scope, and **TikTok is banned in India** — so this is a
cross-market creative-grammar source only, never an India delivery source.

**Date checked: —.**

## Reddit API (F9 audience lane)

**From the board (undated):** free tier, OAuth. Used for audience voice — problems,
wording, objections — in `r/IndianFashion`, `r/india` and category subreddits.
Auth: `SECRET_NAME_REDDIT_CLIENT_SECRET`.

**Date checked: —.** Record the rate limit and the current stance on commercial use before
the lane ships.

## Weather + calendar (F9 context lane)

**From the board (undated):** Open-Meteo (free), IMD monsoon onset, plus a festival and
shopping-event calendar (Diwali, GRT, EOSS).

**Date checked: —.** Confirm Open-Meteo's licence and rate limit, and decide where the
festival calendar comes from, in an ADR before implementing. The lane's budget is two
calls, so a free source with a clear licence beats a better one with an unclear one.

---

## Paid / scraper sources — the India path, NOT APPROVED

Recorded on the board (§A3) with indicative prices: a Meta Ad Library web scraper
(~$0.20–$5.00 per 1,000 ads, covers India commercial ads), a Google Ads Transparency web
scraper (the website is global even though the dataset is not), a TikTok Creative Center
scraper (~$2.00–$3.20 per 1,000 creatives, carrying CTR tier and 2s/6s view rates), and a
marketplace review-text scraper (Amazon exposes no review text through any API).

**These prices are undated and indicative. None of these sources is approved.** They are a
terms-of-service decision, not an implementation detail.

## India competitor-ad sourcing — OPEN

Every free official ad-transparency source stops short of India: Meta's API returns
commercial ads for EU/UK only, Google's transparency dataset covers EEA + Turkey, and
TikTok is banned in India. India short-form is Instagram Reels and YouTube Shorts.

The board's recommendation: free APIs for EU/UK plus YouTube and Instagram from day one;
run the kill test on hand-collected India data; buy the India scraper **only** if that test
shows competitor evidence actually improves the storylines.

**Do not build the competitor lane's India path until this is decided.** The lane ships
with the EU/UK and YouTube paths and the India adapter stays a declared gap. See
`docs/architecture.md`, "DECISION FOR THE CEO".
