# Architecture — Ad Storyline Engine

> Mirrored from the Miro board. If the board and this file disagree, this file is the source of truth for implementation and the board should be corrected.

Read top to bottom: sources, the open decision, the data layer, the pipelines, the workflow, the production handoff.

## Legend

- **OWN** — Brand-owned, already in Spanner
- **FREE** — External, free official API
- **PAID** — External, paid API / scraper
- **NEW** — New table to build
- **CUR** — Curated knowledge (human-owned)
- **CAMP** — Per-campaign store
- **PROC** — Processing step
- **DEC** — Decision / risk to resolve
- **OUT** — Customer-facing output


---

## A · SOURCE LAYER — where every fact actually comes from

### A1 · BRAND-OWNED — already captured in Spanner

**Brand onboarding form**

    → brand_guides
    positioning · product_or_service · brand_personality
    tone_of_voice ×4 axes · target_audience gender/age/
    ethnicity/income/location/size_fit
    color · typeface · design_style · product_categories

**Brand site + document crawl**

    → websites (url, last_scraped_at)
    → document (file_name, file_url)
    → assets (asset_url, tag, body_type)

**Social handles connected**

    → instagram_nodes · pinterest_nodes
    → facebook_nodes · storefronts (marketplace_id)

**Own-channel post scrape**

    → post_table (caption, platform, asset_likes,
    asset_comment_count, asset_date_posted, pinterest_saves)
    → image_urls_data (url_hash, qc_status, asset_duration)
    → brand_references (+4 vector columns)

**Amazon storefront crawl**

    → amazon_products
    asin · title · bullets · description · price · bsr
    rating · review_count · has_video · has_aplus
    category_hierarchy · raw_json

**Existing analysis pipeline**

    → analysis_jobs → analysis_results
       (node_label, category, sub_category, properties)
    → analysis_result_edges (rel_type) = property graph

**Moodboards + rules**

    → brand_moodboards · brand_moodboard_images
    → brand_moodboard_rules (instruction, node_ids)

**Competitor list**

    → brand_competitor (competitor_brand_id)
    → brand_guide_competitors (name, url)

**Production + render history**

    → reference_frames (angle_video_prompt, duration,
       voiceover_script, caption_script)
    → bg_masters (prompt_text, prompt_referenceId,
       prompt_frameId, prompt_duration)
    → bg_master_customization_clippedVersions
       (startTime, endTime, transition, captionText, voiceoverText)

### A2 · EXTERNAL · FREE OFFICIAL APIs — verified against docs

**Meta Ad Library API /ads_archive**

    FREE · ID verification + dev app · ~2 wks to access
    ALL ADS: id, ad_creation_time, ad_delivery_start_time,
    ad_delivery_stop_time, ad_snapshot_url, page_id, page_name,
    ad_creative_bodies / link_titles / captions / descriptions,
    publisher_platforms, languages, total_reach_by_location
    EU/UK ONLY: eu_total_reach, target_ages, target_gender,
    target_locations, age_country_gender_reach_breakdown
    POLITICAL ONLY: spend, impressions, demographic_distribution
    PARAMS: search_terms | search_page_ids, ad_reached_countries(req),
    ad_active_status, ad_delivery_date_min/max, media_type
    ⚠ ad_type=ALL returns EU/UK only → NO India commercial ads

**Instagram Graph business_discovery**

    FREE · needs IG professional account + token
    Account: followers_count, media_count, id
    Media: id, caption, media_type, media_url, permalink,
    timestamp, like_count, comments_count, view_count
    ⚠ view_count mixes paid + organic
    ⚠ no age-gated accounts; media_url dropped for licensed
       audio / flagged / download-disabled reels
    ⚠ cannot GET the returned media object directly
    ✓ THE usable India route for competitor + creator organic

**Instagram hashtag search**

    ⚠ NOT a research corpus
    30 unique hashtags per rolling 7 days per account
    App Review + business verification required
    public professional accounts only · no Stories
    ranking algorithm changes 16 Feb 2027

**YouTube Data API v3**

    FREE · 10,000 units/day · covers India fully
    search.list        1 unit — but capped 100 CALLS/DAY ← bottleneck
    videos.list        1 unit
    commentThreads.list 1 unit ← comment mining is cheap
    channels.list      1 unit
    playlistItems.list 1 unit
    captions.list      50 units
    Quota resets midnight Pacific

**BigQuery bigquery-public-data.google_trends**

    FREE ≤1TB/mo
    international_top_terms + international top rising
    ~50 countries · ISO country + ISO-3166-2 region
    refresh_date, country_code, region_name, term, rank, score
    daily refresh · 5-year backfill per term
    ⚠ PARTITIONS EXPIRE AFTER 30 DAYS
    → must snapshot into our own table or history is lost

**BigQuery google_ads_transparency_center**

    FREE · creative_stats + removed_creative_stats
    advertiser, creative_id, format, ad page link,
    first/last shown date, impression ranges,
    targeting approach, topic, paid-by
    ⚠ impression ranges = EEA + Turkey only, from 2023-03-01
    ⚠ NO headlines, descriptions, landing pages, image or video
    ⚠ ads shown only in India do not appear

**TikTok Commercial Content API**

    FREE · scope research.adlib.basic · approved research project
    POST /v2/research/adlib/ad/query/
    ad.id, first_shown_date, last_shown_date, status,
    videos[].url, image_urls, reach.unique_users_seen (bucketed)
    advertiser.business_id / business_name / paid_for_by
    filters: ad_published_date_range (min ≤1yr, required),
    country_code_list, ad_type, ad_status, ad_reach, ages, gender
    max_count = 10 per page
    ⚠ EU/DSA scope · ⚠ TikTok is BANNED IN INDIA
    → cross-market creative grammar only, never India delivery

**Reddit API**

    FREE tier · OAuth
    audience voice: problems, wording, objections
    r/IndianFashion, r/india, category subs

**Weather + calendar**

    Open-Meteo (free) · IMD monsoon onset
    festival + shopping-event calendar (Diwali, GRT, EOSS)
    → the timing lane

### A3 · EXTERNAL · PAID / SCRAPER — the India path

**Meta Ad Library — web scraper (Apify-class actor)**

    ~$0.20–$5.00 per 1,000 ads
    Covers India commercial ads (the API does not)
    Gives: creative media, ad copy, page name,
    started-running date, still-active flag,
    per-carousel-card creatives, variant families
    ⚠ no spend / impressions for commercial ads anywhere

**Google Ads Transparency — web scraper**

    Website is GLOBAL (dataset is not)
    Returns: countries each ad ran in, ad text,
    YouTube video IDs, image URLs
    ⚠ text often missing; many search ads are rendered images
    ⚠ open-source scrapers break when the page changes

**TikTok Creative Center — scraper**

    ~$2.00–$3.20 per 1,000 creatives
    Top Ads: CTR tier, 2-second + 6-second view rates,
    likes, brand, industry, objective, video URL
    = best free-shaped PERFORMANCE data anywhere
    ⚠ a trending leaderboard, not a competitor's full ad set
    ⚠ check ToS before commercial reliance

**Marketplace review-text scraper**

    Amazon gives NO review text through any API
    → scraping is the only route to customer wording
    Feeds the audience-voice lane


---

## DECISION FOR THE CEO — India competitor-ad coverage

**THE CONSTRAINT**

    Every free official ad-transparency source stops short of India:
    • Meta Ad Library API — commercial ads EU/UK only
    • Google transparency BigQuery — EEA + Turkey only
    • TikTok — banned in India since 2020
    India short-form = Instagram Reels + YouTube Shorts.

**OPTION 1 — free sources only**

    YouTube Data API + IG business_discovery + BQ Trends
    Cost: ₹0
    We get: creator/organic patterns, audience voice, timing
    We do NOT get: what competitors are PAYING to run in India
    Competitor lane stays an open gap

**OPTION 2 — add scrapers for India**

    Meta Ad Library web + Google Transparency web
    ~$0.20–$5.00 per 1,000 ads
    We get: live India competitor creative + longevity
    Risk: ToS exposure, breakage, ongoing cost
    Decide BEFORE the ingestion phase, not during it

**RECOMMENDATION**

    Free APIs for EU/UK + YouTube + Instagram from day one.
    Run the week-7 kill test on hand-collected India data.
    Only buy the India scraper if that test shows competitor
    evidence actually improves the storylines.


---

## B · DATA LAYER — what we store, and why we never re-extract

### B1 · NEW — shared external intelligence (cross-tenant, NO brand_id)

**ext_advertisers**

    PK (platform, advertiser_ext_id)
    name · page_id · domain · category_guess
    markets[] · first_seen · last_seen

**ext_ad_creatives**

    PK (platform, ad_ext_id)
    advertiser_ext_id · market · languages[]
    delivery_start · delivery_stop · is_active
    first_seen_at · last_seen_at · days_active
    variant_group_hash · creative_text · cta_type
    link_domain · publisher_platforms[] · media_uri
    media_hash · snapshot_url · reach_bucket
    source ENUM(meta_api|meta_scrape|google_bq|
      google_scrape|tiktok_api|tiktok_cc)
    rights_class ENUM(analysis_only|showable)
    collected_at · retention_until

**ext_ad_activity_snapshots (INTERLEAVE IN ext_ad_creatives)**

    PK (platform, ad_ext_id, snapshot_date)
    is_active · days_active · sibling_variant_count

    ★ THE LONGEVITY TRACKER
    Advertisers kill losers fast, so run-length is the
    only free performance proxy that exists.
    Cheap re-check — never re-runs extraction.

**ext_creative_analysis**

    PK (platform, ad_ext_id, extractor_version)
    hook_type · hook_description
    brand_asset_first_s · product_first_frame_s
    beat_structure JSON · scene_count · cuts_per_10s
    benefit_claimed · emotion_primary · visual_style
    setting · cast_type · vo_transcript · ocr_text
    duration_s · aspect_ratio · creative_territory
    ~creative_embedding · ~thumbnail_embedding

    ★ KEYED BY extractor_version
    → extract once per ad, forever
    → re-extract ONLY when the model version bumps

**ext_creator_profiles ext_creator_posts**

    handle · platform · followers_count · media_count
    niche · market
    posts: caption · media_type · like_count
    comments_count · view_count · timestamp
    permalink · ~post_embedding
    Source: IG business_discovery + YouTube

**ext_audience_voice**

    PK (source, source_ext_id)
    product_category · market · raw_hash
    problem · emotion · desired_outcome · context
    product_link · sentiment · confidence
    observed_at · ~voice_embedding

    Structured extraction, NOT sentiment scoring

**ext_trend_signals**

    PK (source, market, region, term, as_of_date)
    rank · score · is_rising · category

    ★ EXISTS BECAUSE BigQuery trends partitions
    expire after 30 days — snapshot or lose history

**ext_context_calendar**

    PK (market, date)
    weather_summary · monsoon_flag · festival
    shopping_event · sports_event

### B2 · NEW — curated knowledge (slow clock, human-owned)

**creative_priors**

    prior_id · statement · effect_metric · effect_size
    population · sample_size · source_org · source_url
    published_at · valid_until · applies_to JSON
    version · confidence

    ★ Ships BEFORE any connector works.
    Makes release 1 explainable, and is the baseline
    the whole research layer has to beat.

**category_grammar**

    PK (category_id, market, duration_bucket)
    beat_template JSON · shot_vocabulary[]
    do_rules[] · avoid_rules[]
    derived_from_ad_ids[] · support_count · refreshed_at

    How this category is normally shot —
    mined from ext_creative_analysis, reviewed by a human

**producibility_profile**

    PK (capability_key)
    supported · constraints JSON
    max_product_locked_shots
    max_cast_continuity_shots
    text_render_quality · notes · updated_at

    Mirrors what bg_masters + reference_frames
    can actually render today

### B3 · NEW — per-campaign stores

**storyline_campaigns**

    campaign_id · brand_id · entity_id · user_id
    product_ref JSON (asin / asset_ids / catalog)
    intent JSON (duration_s, platform, aspect_ratio,
      objective, market, language, cta, direction)
    status · job_id · created_at

**research_plans**

    campaign_id · lanes JSON
    mode per lane ENUM(internal|live|hybrid)
    freshness_sla · call_budget · planner_version

**research_cache**

    PK cache_key = hash(lane, params, market, freshness_bucket)
    payload JSON · source_ids[] · fetched_at · ttl_s · hit_count

    TTL BY CLOCK:
      creative_priors      ∞
      category_grammar     90 d
      competitor landscape 7–14 d
      trends               1–7 d
      weather / calendar   1 d

**evidence_items**

    evidence_id · campaign_id
    claim_type ENUM(fact|observation|prior|hypothesis)
    statement · source_type · source_ref · source_url
    geography · sample_desc · metric JSON
    confidence · observed_at · decays_at · limitations[]

    ★ Never collapse the four claim types.
    That is how a creative guess becomes a
    performance guarantee.

**story_concepts**

    concept_id · campaign_id · title · premise · territory
    hypothesis JSON {we_believe, so_if, then, wrong_if}
    rubric_scores JSON · rank · gate_status
    ~concept_embedding · model_version · created_at

**concept_beats (INTERLEAVE IN story_concepts)**

    PK (concept_id, beat_idx)
    start_s · end_s · beat_name · visual_description
    action · camera
    product_lock ENUM(product_locked|free)
    source_asset_ref → brand_references.id
                     / image_urls_data.id
    keyframe_prompt · voiceover · on_screen_text
    continuity_group

**concept_claims (INTERLEAVE)**

    claim_text
    provenance ENUM(observed|supplied|verified)
    source_ref · gate_status

    Only `verified` may reach a script

**concept_evidence**

    PK (concept_id, evidence_id)
    role (supports_hook | supports_claim | supports_setting)

**concept_feedback**

    PK (concept_id, event_id)
    event_type ENUM(selected|rejected|edited|regenerated)
    reason_code · edit_diff JSON · user_id · created_at

**campaign_outcomes**

    campaign_id · concept_id
    published_ref → bg_masters.id / joborders.id
    platform · impressions · retention_3s · ctr
    conversions · spend · objective · window · as_of

**eval_benchmarks eval_runs**

    benchmark_id · campaign_fixture · expert_criteria
    run_id · variant(A|B|C|D) · system_version
    machine_scores · human_pref · latency_ms · cost_usd

### B4 · EXISTING tables the engine reads (no change needed)

**brand_guides (+ interleaved)**

    the whole brand context object
    ~brand_embedding already exists

**brand_references**

    ★ the richest table we own
    image_text_description · style · platform
    foreground_prompt · background_prompt
    face_orientation · aspect_ratio · duration
    ~combined_vector · ~image_url_embeddings
    ~bg_remove_url_embeddings
    ~background_image_embeddings

**post_table → image_urls_data**

    own-channel engagement + the url_hash
    dedupe convention we reuse for ext_ad_creatives

**analysis_results + edges**

    existing property graph —
    the storyline engine writes into it,
    it does not replace it

**amazon_products**

    verified product facts: bullets, price,
    bsr, rating, review_count, has_video

**brand_moodboard_rules**

    instruction + node_ids
    = brand guardrails already expressed as rules

**reference_frames**

    ★ the existing SHOT primitive
    angle_video_prompt · duration · priority
    voiceover_script · caption_script
    → concept_beats maps 1:1 onto this

**bg_masters + clippedVersions**

    ★ the existing RENDER primitive
    prompt_text · prompt_referenceId · prompt_frameId
    startTime · endTime · transition
    captionText · voiceoverText
    → this is why producibility is checkable


---

## C · PIPELINES — offline vs online, split by how fast a fact decays

### THE STORAGE RULE (answers: should the research agent store what it extracts?)

**YES — but keyed by external ID, not by campaign**

    Extraction is keyed (platform, ad_ext_id, extractor_version).
    The FIRST campaign in a category pays for extraction.
    Every later campaign in that category just reads.

    Three stores, three lifetimes:
    1. ext_* — permanent, shared across all tenants, extracted once
    2. *_snapshots / ext_trend_signals — cheap re-check on a schedule,
       never re-runs the expensive multimodal pass
    3. research_cache + evidence_items — per campaign; cache has a
       clock-based TTL, evidence is kept forever for audit

    Dedupe on media_hash, reusing the url_hash convention
    already in image_urls_data.

### C1 · OFFLINE INGESTION — nightly / weekly, cost amortised

**1 · Scheduler**

    Cloud Scheduler → Pub/Sub
    per-source cadence + backoff

**2 · Source connectors**

    one adapter per source
    normalises auth, paging, quota
    (YouTube 100 search-calls/day budget lives here)

**3 · Raw + rights store**

    GCS. Keep the source artifact once.
    Every row tagged analysis_only | showable
    + retention_until

**4 · Dedupe**

    media_hash + (platform, ad_ext_id)
    skip anything already extracted at this
    extractor_version ← the no-re-extract gate

**5 · Multimodal extraction**

    scene-cut sampling, NOT every frame
    + ASR + OCR → structured creative record
    writes ext_creative_analysis

**6 · Longevity re-check**

    re-queries only is_active + variant count
    writes ext_ad_activity_snapshots
    cheap, high frequency

**7 · Index + aggregate**

    pgvector/Spanner vector index on embeddings
    roll up into category_grammar candidates
    for human review

### C2 · ONLINE PER-REQUEST — the only lane the customer waits on

**1 · POST /campaigns/{id}/recommendations**

    returns job_id immediately — never holds the request
    progress streamed: understanding product → researching →
    generating → evaluating

**2 · Context builder**

    reads brand_guides, amazon_products, brand_references,
    brand_moodboard_rules — all tenant-scoped
    runs vision on product images
    TAGS EVERY FACT observed | supplied | verified

**3 · Research planner**

    picks lanes, sets freshness SLA, sets call budget
    writes research_plans
    per lane: internal | live | hybrid

**4a · Internal retrieval**

    metadata filter → keyword → vector → longevity rerank
    hits research_cache first

**4b · Tool gateway**

    approved sources only · rate-limited · every call logged
    enforces the planner's budget
    agent cannot call arbitrary APIs

**5 · Evidence pack**

    deduped, staleness-checked, claim-typed
    persisted to evidence_items with the job

**6 · Insight + territories**

    benefit × need matching · whitespace · fatigue
    writes falsifiable hypotheses
    then 6–8 deliberately unlike concepts

**7 · Storyboard generation**

    duration structure → beats → shots → keyframe prompts
    sets product_lock per shot
    writes story_concepts + concept_beats

**8 · Gates → rank**

    claim gate · brand+policy gate · producibility gate
    then rubric → pairwise → MMR diversity select 5 of 8

**9 · Response**

    3–5 ranked concepts, evidence IDs resolved to
    sources + dates + limitations


---

## D · WORKFLOW — refined, with what changed from v1 marked

### Stage-by-stage, with the v1 corrections

**1 · INPUT**

    Brand + Product + Intent
    CHANGED: intent is the most load-bearing input and the
    cheapest to collect — it is a form, so it is always reliable.
    Brand profile is usually THIN for our seller base;
    design the cold-start path as the default.

**2 · CONTEXT**

    BrandCtx · ProductCtx · CampaignCtx
    CHANGED: provenance tagging is new and non-negotiable.
    A vision model can see a rubber outsole.
    It cannot conclude wet-grip performance.

**3 · RESEARCH**

    6 lanes, planner-selected, budgeted
    CHANGED: lanes now map to REAL sources with known limits,
    not to aspirational ones. Creative priors is a lane that
    needs no fetch at all.

**4 · INSIGHT**

    benefit × need · whitespace · fatigue
    CHANGED: output is a falsifiable hypothesis
    (we believe / so if / then / wrong if),
    not a rationale paragraph.

**5 · GENERATION**

    territories → beats → shots → keyframes
    CHANGED: duration is a STRUCTURE, not a trim.
    5s = one beat. 15s = hook/demo/payoff. 30s = setup/turn/resolve.
    CHANGED: every shot carries product_lock.

**6 · GATES + RANK**

    CHANGED: three HARD gates, one of which asks whether
    bg_masters can actually render it.
    CHANGED: no hand-picked weights — rubric, pairwise,
    MMR diversity; learned ranking only once choice data exists.

**7 · OUTPUT**

    3–5 ranked concepts + beat sheet + shot list
    + why-this + sources + caveats
    CHANGED: delivery object is a concept, not a script.

**8 · FEEDBACK**

    choice → approval → performance, kept as THREE
    separate signals.
    CHANGED: a customer liking a concept is not evidence it sells.


---

## E · HANDOFF TO PRODUCTION — why this engine belongs in our stack

**concept_beats**

    start_s · end_s · camera · product_lock
    keyframe_prompt · voiceover · on_screen_text

**→ reference_frames**

    angle_video_prompt ← keyframe_prompt
    duration ← (end_s − start_s)
    voiceover_script ← voiceover
    caption_script ← on_screen_text
    priority ← beat_idx

**→ bg_masters**

    prompt_text ← keyframe_prompt
    prompt_referenceId ← source_asset_ref
      (a REAL catalogue image for product-locked shots)
    prompt_frameId ← reference_frames.id
    prompt_duration ← beat duration

**→ clippedVersions**

    startTime / endTime ← beat timecodes
    transition · captionText · voiceoverText
    = the finished video timeline

**WHY THIS MATTERS**

    Generated video averages ~3 attempts per usable shot and
    re-samples character identity every generation, so a cast
    drifts after 3–4 clips.
    Locking keyframes first settles framing, product fidelity
    and cast at IMAGE prices instead of VIDEO prices.
    We already produce product imagery — so the keyframe stage
    is a capability we have, not one we buy.
    That is the reason this engine belongs in our product
    and not in a generic script tool.


---

## Edges — what feeds what

| From | To | Label |
|---|---|---|
| `a1_form` | `x_bg` |  |
| `a1_posts` | `x_br` |  |
| `a1_amz` | `x_amz` |  |
| `a1_analysis` | `x_an` |  |
| `a1_prod` | `x_rf` |  |
| `a2_meta` | `t_ads` | EU/UK only |
| `a3_meta` | `t_ads` | India path |
| `a2_gadt` | `t_ads` | EEA+TR |
| `a3_gadt` | `t_ads` | India path |
| `a2_tiktok` | `t_ads` | grammar only |
| `a3_tt` | `t_ads` |  |
| `a2_meta` | `t_adv` |  |
| `a2_ig` | `t_crt` |  |
| `a2_yt` | `t_crt` |  |
| `a2_yt` | `t_voice` | commentThreads |
| `a2_reddit` | `t_voice` |  |
| `a3_rev` | `t_voice` | review text |
| `a2_trends` | `t_trend` | snapshot before 30d expiry |
| `a2_ctx` | `t_cal` |  |
| `t_ads` | `p4` |  |
| `p4` | `p5` | only if unseen |
| `p5` | `t_cre` |  |
| `p6` | `t_snap` |  |
| `t_cre` | `t_gram` | mined, human-reviewed |
| `x_rf` | `t_prod` | capability truth |
| `t_cre` | `o4` |  |
| `t_snap` | `o4` | longevity rerank |
| `t_voice` | `o4` |  |
| `t_trend` | `o4` |  |
| `t_gram` | `o7` |  |
| `t_prior` | `o7` | no fetch needed |
| `x_bg` | `o2` |  |
| `x_br` | `o2` |  |
| `x_amz` | `o2` |  |
| `x_mb` | `o9` | brand gate |
| `t_prod` | `o9` | producibility gate |
| `o1` | `o2` |  |
| `o2` | `o3` |  |
| `o3` | `o4` |  |
| `o3` | `o5` |  |
| `o4` | `o6` |  |
| `o5` | `o6` |  |
| `o6` | `o7` |  |
| `o7` | `o8` |  |
| `o8` | `o9` |  |
| `o9` | `o10` |  |
| `o6` | `t_ev` |  |
| `o8` | `t_beat` |  |
| `o10` | `t_fb` |  |
| `t_fb` | `t_eval` |  |
| `t_out` | `t_eval` |  |
| `t_beat` | `e2` |  |
| `e2` | `e3` |  |
| `e3` | `e4` |  |



---

## F · IMPLEMENTATION LAYOUT — how the above maps onto `src/`

Added in F0. Sections A–E are the design, mirrored from the board. This section is the
code that implements them.

### Packages

| Package | Owns | From this document |
|---|---|---|
| `api/` | FastAPI routers. Parse, delegate, serialise. No business logic. | C2 §1, §9 |
| `domain/` | Pure models and their invariants. No I/O, no project imports. | B3 |
| `repositories/` | Spanner access, one class per aggregate, brand-scoped at this layer. | B |
| `context/` | `BrandCtx` / `ProductCtx` / `CampaignCtx`, provenance tagging. | C2 §2, D §2 |
| `knowledge/` | `creative_priors`, `category_grammar`, `producibility_profile`. | B2 |
| `research/` | Planner, gateway, cache, the six lanes, evidence builder. | C2 §3–5 |
| `ingestion/` | Connectors, dedupe, multimodal extraction, longevity re-check. | C1 |
| `creative/` | Insight, hypothesis, territories, storyboard. | C2 §6–7, D §4–5 |
| `gates/` | Claim, brand/policy, producibility. Hard rejects. | C2 §8 |
| `ranking/` | Rubric, pairwise, MMR diversity. | C2 §8 |
| `llm/` | The one model wrapper, the prompt files, the output schemas. | — |
| `jobs/` | Async workers and handlers. | C2 §1 |

Plus two modules of pure wiring, added in F0: `app.py` (the ASGI factory) and
`api/health.py` (the health endpoint).

### Dependency direction — one-way

```
api/  ─►  services (context, research, creative, gates, ranking)  ─►  repositories/  ─►  Spanner
                                   │
domain/  ◄── imported by everything, imports nothing from this project
```

A repository never imports a service. If an import would break this, that is a blocker to
raise, not something to work around.

### Single-entry-point modules

Exactly one module may do each of these jobs. Enforced by
`tests/unit/test_module_boundaries.py`, which walks the AST of every file in `src/`, so
the rule binds code not yet written.

| Job | The only module allowed |
|---|---|
| Read environment variables | `config.py` |
| Talk to Secret Manager | `secrets.py` |
| Call a model | `llm/client.py` |
| Make a third-party network call | `research/gateway.py` |

### Concurrency

- **Parallel:** the six lanes of C2 §3–4, fanned out with
  `asyncio.gather(..., return_exceptions=True)`. A lane that fails contributes no evidence
  and a recorded failure; it does not fail the request.
- **Sequential:** everything after the fan-out, because each step consumes the previous
  step's output.
- **Never parallel:** the gates. Cheap, ordered, and a claim-gate rejection makes the rest
  moot.
- No shared mutable state between lanes. The evidence pack is the only hand-off, built
  once and immutable thereafter. Every hand-off is a typed object; a stage that returns
  prose is a bug. See `docs/agents.md`.
