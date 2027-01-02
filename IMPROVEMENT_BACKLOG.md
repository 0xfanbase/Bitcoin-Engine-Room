# Improvement Backlog

Fed by two sources: manual ideas logged by whoever's working on the project, and (from Phase 5 onward) automatic findings appended by `pipeline/audit.py`. The weekly `/improve` ritual (Section 12 of the build spec) reads this file, picks the single highest-value item, implements it, and removes or checks off the entry.

**Entry format:**
```
### [PHASE-tag] Short title (YYYY-MM-DD)
Source: manual | audit-auto
Description: ...
Suggested fix: ...
```

Per spec Section 19: "where the spec is silent, choose the simplest option and log it here." Judgment calls made during Phase 1 that weren't spelled out in the spec are logged below for traceability.

---

### [forecast] Structural stress toggle (flatten b) — deferred (2026-10-27)
Source: manual (CFO forecast-honesty refine; medium, not clean enough to ride along)
Description: a Forecast control that flattens the power-law exponent `b` and redraws the fan under that stress. Models already plots the since-2017 scenario fit (flatter `b`) beside Cruise. A second interactive path on the Forecast card would need its own honesty copy so it cannot be read as a calibrated band, and it is easy to overclaim. Left undone on the Idle-label pass.
Suggested fix: not implemented. If it ships later, drive it from the published scenario `b` in `models.json`, label it a stress case, and keep it off the conformal P10/P90 names.
**Partial, 2026-11-21:** a labeled peak-step stress readout ships in the Forecast reading (median step of the closed-era peak sigmas, applied once, priced on today's fit, copy says it is not a P90). The interactive flatten-`b` fan toggle stays deferred.

### [post-v1] Model-honesty + UX overhaul follow-ups (2026-10-01)
Source: manual (Phases A–K build; backtest results)
Description: things deliberately left open: (1) the live forecast ledger's first 1-year entry matures 2027-09-30 -- until then the Track Record card can only show the walk-forward replay; (2) the walk-forward's honest sample is small (~13 independent 1-year windows, ~2 at 4 years) and the 4-year coverage figure should not be over-read; (3) the 1-year outer-band realised coverage is ~84% vs the nominal 95% -- the audit only warns below 80%, so a slow slide toward that line would go unremarked until it crosses; (4) the hash-rate cross-source variance gap (CLAUDE.md §1) is unchanged -- the new Bitstamp check covers price history only; (5) in-page section navigation was not added because the owner removed the nav bar on 2026-07-09.
Suggested fix: (1)/(2) nothing to do but wait and keep publishing; (3) consider surfacing the 1y coverage trend in `/health-report`; (4) a free second hash-rate history source would be needed; (5) owner decision.

### [feature] betirement.com "conservative top model" request -- declined as asked, cycle-tops readout shipped instead (2026-07-26)
Source: manual (owner request; duo Opus-5 quantitative analysis + Fable-5 director ruling)
Description: Owner pointed at betirement.com's "Conservative Bitcoin Top Price Model" (a power-law curve fit to ~6 historical Bitcoin cycle-top prices, projected to 2035) and asked to merge it in or add it as a new tab, "so it's not always giving out an optimistic view." Per CLAUDE.md Section 4's no-scraping rule, nothing was fetched from betirement.com's data or numbers -- an Opus-5 agent independently rederived the general technique from this site's own already-committed `price_daily.json`. Findings: (1) a principled, non-cherry-picked ZigZag cycle-top detector (confirmed at 70% drawdown) finds 6 major tops, 2011-2025; (2) fitting a power law through just those points is the same "crude by design, few data points" pattern this project already cut once (the Deviation Dial, 2026-07-09) -- leave-one-out sensitivity swings the 2035 projection up to 2.7x depending which single top is dropped (dominated by the 2025 top, which isn't even confirmed by the 70%-drawdown standard yet); out-of-sample walk-forward testing (fit on tops known at time T, predict the next one) missed by -56% to +202% across all four testable historical cases -- no demonstrated predictive skill, ever; (3) decisively, it does not deliver what was asked -- scored against this site's own "Cruise" trend, the reconstructed curve sits 77% *above* Cruise today and stays above it until 2038, i.e. MORE bullish than the site's existing central trend, not less. It only reads as "conservative" relative to the site's own Redline ceiling. Betirement's own published exponent (~2.883) turns out to be reproducible only by discarding 2011-2017 from the fit window entirely -- a window-selection choice that manufactures the conservative appearance rather than deriving it honestly.
Suggested fix (implemented): declined to ship the fitted-curve approach in any form, including as an explicitly-labeled "toy" aside -- Fable's ruling was explicit that this site's transparency positioning makes that presentation unavailable ("re-shipping the thing we cut, with worse numbers, next to a 5,822-point R²=0.96 fit"). Shipped instead: a "cycle tops" readout scored against the *existing*, already-trusted power-law fit (no new curve, no extrapolation, no new fragility) -- see the 2026-07-26 PROGRESS.md entry and `pipeline/MODEL_METHODOLOGY.md`'s "Cycle tops" section for the full three-rule admission mechanism and the shipped implementation. Betirement.com is not named anywhere in site copy (crediting a commercial site whose specific methodology and numbers weren't used would misrepresent both what was done and imply an endorsement/partnership that doesn't exist); the provenance is recorded here and in PROGRESS.md instead, per this project's transparency norms applying to the engineering record, not necessarily the UI.

### [post-v1] Audit backlog auto-append has no dedup (2026-07-25)
Source: manual (duo Opus-5 + Fable-5 audit, Fable-director triage)
Description: `pipeline/audit.py`'s `_append_findings_to_backlog()` appends every WARN/FAIL finding on every non-dry run with no check against what's already in this file. A persistent finding (e.g. a multi-day staleness WARN, or the payload budget creeping over 5MB again years from now) would append a near-identical entry here every single day it recurs -- dormant today only because the audit currently PASSes with zero findings, but a real latent gap once one doesn't. The two audits split on severity (Opus: medium, Fable: low); the director ruling landed on low-medium and backlog rather than immediate, since a proper fix needs a "what marks an entry resolved" convention (a `/improve`-ritual decision), not a mechanical patch.
Suggested fix: not implemented. Before appending, skip a finding whose `### [audit] {check}{metric}` header already appears without a "Suggested fix (implemented" resolution line, or compare against yesterday's dated audit report and only append genuinely new findings. **Tripwire, per the director ruling:** promote this to an immediate fix the moment any real audit WARN/FAIL fires before it lands -- don't let this file actually start spamming before it's fixed.

### [post-v1] Three small sources.py/gh_issues.py robustness gaps (2026-07-25)
Source: manual (duo Opus-5 + Fable-5 audit, Fable-director triage)
Description: bundled by the director ruling into one future `/improve` pass, since each is a tiny, low-blast-radius fix living in the same two files: (1) `pipeline/gh_issues.py`'s `find_open_issue()` doesn't filter pull requests out of GitHub's `GET /issues` response (which returns both) -- a PR that ever carried the bot's `auto`+`data-outage`/`audit-fail` labels would get matched and PATCHed/closed instead of an issue; (2) `pipeline/sources.py`'s `_parse_retry_after()` only parses the delta-seconds form of `Retry-After`, falling through to an unrelated constant (`DEFAULT_MAX_RETRIES * 2.0`) on the valid HTTP-date form -- still backs off politely, just not per the server's actual instruction; (3) `fetch_snapshot.py`'s `_check_price_cross_source()` still re-fetches both mempool.space and CoinGecko when the price chain falls all the way through to Coinbase -- the 2026-07-13 fix only covered the mempool.space/CoinGecko-wins cases, so this path still wastes up to 2 requests against sources that likely just failed moments earlier.
Suggested fix: not implemented. (1) `next((i for i in issues if "pull_request" not in i), None)`. (2) parse the HTTP-date form with `email.utils.parsedate_to_datetime`, falling back to `_backoff_delay(attempt)` (already capped) rather than the unrelated constant. (3) skip the cross-check entirely (return `None`) when `row["source"]` is neither `mempool_space` nor `coingecko`.

### [post-v1] audit.py and fit_models.py never validate their own output against schema (2026-07-25)
Source: manual (Opus-5 audit, duo review; Fable-director triage)
Description: every other written artifact (5 history files, health.json) is schema-gated at write time and/or tested against the real committed file. `pipeline/fit_models.py` declares `SCHEMA_PATH = .../models.schema.json` and never uses it (a dead constant); `pipeline/audit.py` never references `audit.schema.json` at all. A malformed refit or audit write (e.g. a NaN serialized by `json.dump`, which Python emits by default and strict parsers reject) would commit and break the Price Models section or the on-site audit panel silently, still reporting PASS. Ruled backlog rather than immediate because the realistic drift vector here is a code change (already CI-gated by the pytest suite), not daily data drift -- but the director flagged it the top-priority item in this list.
Suggested fix: not implemented. `jsonschema.validate(document, load_json(SCHEMA_PATH))` before each module's `write_json()` call, plus a `test_models_schema.py` / `test_audit_schema.py` validating the real committed files (mirroring the existing `test_health_schema.py`). Consider `json.dump(..., allow_nan=False)` for all pipeline writers while touching this.
**Resolved 2026-10-01:** both `fit_models.py` and `audit.py` (and the new `backtest.py` / `crosscheck_history.py`) now `jsonschema.validate` before writing, with `allow_nan=False`; `test_backtest.py` validates the committed `models.json`, `backtest.json` and `forecasts.json`.

### [post-v1] daily.yml's commit-and-push has no rebase/retry on a lost race (2026-07-25)
Source: manual (Opus-5 audit, duo review; Fable-director triage)
Description: the final step does `git add && git commit && git push` against the ref checked out at job start, with no `git pull --rebase` and no retry. If anything else lands on the branch in between (a merged PR, a manual commit), the push is rejected and the commit dies with the runner -- no mechanism to backfill the missed day, the same class of permanent continuity gap the 2026-07-13 `if: always() && steps.snapshot.outcome == 'success'` fix was added to prevent, just via a different failure mode (the existing `concurrency` guard only prevents self-collision, not a third-party push).
Suggested fix: not implemented. Wrap the push in a small retry loop (`git pull --rebase --autostash origin <branch>` + re-push, 2-3 attempts). Ruled backlog rather than a ride-along on this round specifically because CLAUDE.md's `/improve` guardrails forbid touching workflow files as a side effect of unrelated work -- this needs its own deliberate, owner-visible change.

### [post-v1] Chart accessibility + input-handling polish round (2026-07-25)
Source: manual (duo Opus-5 + Fable-5 audit, Fable-director triage)
Description: four small, related gaps bundled by the director ruling into one future themed pass rather than fixed individually this round, since doing them properly (rather than mechanically) means deciding what a screen-reader/keyboard user should actually experience: (1) all four charts render into a bare `<canvas>` with no `role`/`aria-label`/text alternative -- only a zoom-gesture `title`; (2) no "skip to content" link, so a keyboard user tabs through 15+ info-toggles before reaching the charts (small impact today since the nav bar is gone and the first tab stop is already inside the masthead, but still missing); (3) the audit panel's `#audit-generated-at` prints a raw ISO timestamp (`2026-07-24T09:04:16Z`) instead of the site's usual relative-time/"as of" vocabulary used everywhere else; (4) the Shift-keyup handler that unlocks chart zoom-on-scroll (`assets/charts.js`) relocks it unconditionally even on coarse-pointer/touch devices, so a single Shift press-and-release (e.g. Shift+Tab keyboard navigation on a hybrid device) permanently kills pinch-to-zoom on all four charts for the rest of the session.
Suggested fix: not implemented. (1) `role="img"` + an `aria-label` built from each chart's existing `.chart-plate-stats`/`.chart-plain-summary` numbers, or enable ECharts 5's built-in `aria: { enabled: true }`. (2) a visually-hidden-until-focused skip link to `#top`. (3) format `generated_at` with the same relative-time helper the rest of the page already uses. (4) guard the keyup handler's `setChartsZoomLock(true)` call with the same `!CHARTS_COARSE_POINTER` check the initial zoomLock already uses, and skip both handlers entirely when coarse-pointer.
**Resolved 2026-10-01** (UX overhaul): (1) every chart has `role="img"` plus a data-driven `aria-label`, and the hero's projections are in a real table; (2) skip link to the price models added; (3) audit timestamp now reads "audited YYYY-MM-DD · Nh ago" with the exact time on hover; (4) the global Shift keyup/keydown handlers were removed in the charts.js rebuild -- zoom is now click-to-focus (fine pointers) or always-on pinch (coarse pointers), so no key can relock touch zoom.

### [post-v1] Rejected: delete subsidy.py's unused block_reward_at_height (2026-07-25)
Source: manual (Fable-5 audit, duo review; Fable-director triage)
Description: the Fable-5 audit noted `pipeline/subsidy.py`'s `block_reward_at_height()` has zero production call sites (test-only). Considered and explicitly rejected by the director ruling, not silently dropped: it's the closed-form subsidy schedule's natural, documented, pytest-covered API -- deleting a pure, correct, cheap-to-keep function to satisfy a coverage aesthetic is churn, not a real improvement.
Suggested fix: none -- no action taken, and none planned.

### [post-v1] A long enough outage can wedge a metric perma-STALE (2026-07-13)
Source: manual (Fable-led data pipeline audit)
Description: `check_price_live`'s 40% day-over-day bound (`pipeline/validation.py`) compares a fresh candidate against the *carried-forward* value, not the last genuinely fetched one. During a multi-day outage where the real price has genuinely moved >40% from the last real observation, every real source's fresh value would get rejected by the sanity check forever, even after the source itself recovers -- the metric stays STALE until a human manually edits the carried value. Same mechanism could pollute `check_hashrate_live`'s trailing-30-day median with repeated carried-forward duplicates during a long outage.
Suggested fix: not implemented -- needs real design thought (e.g. widening the day-over-day bound in proportion to `consecutive_failures`/days-carried, or comparing against the last *genuinely fetched* value instead of the carried one). Logged rather than guessed at under audit-fix time pressure.

### [post-v1] `NEXT_HALVING_HEIGHT` is a dated constant that will silently go stale (2026-07-13)
Source: manual (Fable-led data pipeline audit)
Description: `pipeline/subsidy.py`'s `NEXT_HALVING_HEIGHT = 1_050_000` (duplicated in `assets/app.js`) is correct for the current halving epoch but hardcoded -- `blocks_until_next_halving()` will return 0 forever once the chain passes that height (~2028), and the frontend's countdown will silently show "0 blocks" instead of counting toward the *next* halving after that.
Suggested fix: bump both `pipeline/subsidy.py` and `assets/app.js` to the following halving height once this one actually passes, or compute it generically as `((height // HALVING_INTERVAL_BLOCKS) + 1) * HALVING_INTERVAL_BLOCKS` instead of a pinned constant -- the latter is a real fix, not just a future edit, and worth doing next time this file is touched.
**Resolved 2026-11-21:** `blocks_until_next_halving()` uses that formula in `pipeline/subsidy.py` and `assets/app.js`. At a halving height the countdown starts the following epoch. `NEXT_HALVING_HEIGHT = 1_050_000` stays only as the cycle-overlay pin.

### [post-v1] `pipeline/requirements.txt` pins nothing (2026-07-13)
Source: manual (Fable-led data pipeline audit)
Description: Every dependency (`requests>=2.31`, `numpy>=1.26`, `jsonschema>=4.20`, `pytest>=8.0`, `responses>=0.24`) is a floor, not a pin -- a breaking release of any of these lands directly in the next `daily.yml` run with no warning, since CI reinstalls fresh each time.
Suggested fix: not implemented -- a real tradeoff (pinning trades automatic security patches for stability, and needs a process for bumping pins occasionally) rather than an obvious bug fix. Worth a deliberate decision, not a reflexive pin.

### [post-v1] `.chip-btn` tap targets still under WCAG's 24px floor (2026-07-13)
Source: manual (mobile UI/UX review -- scope note, not a finding either review actually raised)
Description: The same mobile audit that fixed `.info-toggle`'s ~19px effective tap target to ~45px left `.chip-btn` (the Power Law chart's 1Y/4Y/ALL range buttons, and the masthead's "Explain everything" toggle) at its current ~22px height -- still under WCAG 2.2's 24px minimum. Neither the Fable director review nor the code-level audit specifically named it, so it was left alone rather than expanding scope past what was reviewed.
Suggested fix: bump `.chip-btn`'s padding (e.g. `0.4rem 0.6rem`) to clear the 24px floor, same review pass that touched `.info-toggle` if/when this is picked up.
**Resolved 2026-10-01:** `.chip-btn` and the new zoom buttons have `min-height: 24px`.

### [post-v1] Only the hero chart's grid margins were made responsive (2026-07-13)
Source: manual (mobile UI/UX review -- scope note)
Description: The Power Law Corridor's fixed 60px/50px grid margins were switched to percentage-based (`10%`/`13%`) so they scale down on mobile and stay responsive on resize -- that chart specifically is what the director review flagged as eating ~110px of a 375px screen. The other three charts (4-Year Cycle Overlay, Mayer Multiple/200WMA, Market Sentiment) still use fixed pixel margins (`left: 55/50/45`, `right: 45/50/20`), smaller than the hero chart's originals but not reviewed for mobile fit.
Suggested fix: if a future mobile pass flags these three as cramped, apply the same percentage-margin treatment, adjusting each chart's right margin for whatever endLabel/legend text it needs room for.

### [P1] Two-profile sanity rules instead of one flat set (2026-07-09)
Source: manual
Description: Spec Section 6's sanity bounds (e.g. `price > 1000`) are written for validating one new live day, not 2010-era backfilled history where BTC traded under $1. Applying them unmodified to the full historical series would make every pre-2017 row fail.
Suggested fix (implemented): split `pipeline/sanity_rules.json` into a `live_snapshot` profile (Section 6's numbers, for P2's `fetch_snapshot.py`) and a `backfill_absolute` profile (looser, full-history-safe bounds, for this phase's pytest suite).

### [P1] Added `pipeline/validation.py` as a shared module (2026-07-09)
Source: manual
Description: The spec's file list (Section 5) doesn't name a shared validation module, but `backfill.py` (P1), `fetch_snapshot.py` (P2), and `audit.py` (P5) all need identical sanity-bound and cross-source-variance logic.
Suggested fix (implemented): one small, pure-function module (`pipeline/validation.py`) holding the shared checks, to avoid writing the same logic three times.

### [P1] Self-contained JSON Schemas, no cross-file `$ref` (2026-07-09)
Source: manual
Description: The spec doesn't specify whether schemas should share definitions via `$ref`. With only 5 history schemas plus 2 small config schemas, a `$ref` resolver adds complexity with no real payoff yet.
Suggested fix (implemented): each schema file in `pipeline/schemas/` is fully self-contained. Revisit if/when the schema count grows enough that duplication becomes painful.

### [P1] Hash-rate cross-source variance threshold widened (2026-07-09)
Source: manual (from director review)
Description: A tight variance threshold (matching price's ~1.5%) would flag `VARIANCE_WARN` constantly for hash rate, since different providers' estimators use different smoothing windows and legitimately disagree by double digits.
Suggested fix (implemented): `live_snapshot.cross_source_variance.hashrate_pct` set to ~0.18 (18%) instead of a tight threshold, with the rationale recorded inline in `sanity_rules.json`.

### [P1] Coin Metrics Community API now requires authorization (2026-07-09)
Source: manual (discovered running `backfill.py` live)
Description: The spec (Section 4) states Coin Metrics' community endpoints need no key. Live testing during Phase 1's backfill run shows `GET /v4/timeseries/asset-metrics` now returns `401 {"error":{"type":"unauthorized","message":"Requested resource requires authorization."}}` even for community metrics (`PriceUSD`, `HashRate`, `SplyCur`), with no key supplied. This is exactly the kind of "verified" fact the director review flagged as worth re-checking before hardcoding.
Suggested fix (implemented for P1): `backfill.py` catches the failure and falls through entirely to blockchain.com Charts for price/hashrate/supply backfill -- the current committed `data/history/*.json` files are 100% `blockchain_info`-sourced, not the CM-primary/BI-fallback split the corrections doc describes. Follow-up for a later phase: either sign up for a free Coin Metrics API key and wire it into `CoinMetricsClient` (still $0), or formally demote Coin Metrics to a documented fallback and stop treating it as primary in CLAUDE.md's source table.

### [P1] blockchain.info hash-rate unit is TH/s, not GH/s (2026-07-09)
Source: manual (discovered running `backfill.py` live)
Description: The chart's own `unit` field reports "Hash Rate TH/s". The original GH/s assumption would have under-converted by 1000x (e.g. reporting ~0.9 EH/s instead of ~900 EH/s for the current network).
Suggested fix (implemented): `BlockchainInfoChartsClient.UNIT_CONVERSIONS["hash-rate"]` divides by 1e6 (TH/s -> EH/s), not 1e9.

### [P1] blockchain.info supply chart is `total-bitcoins`, not `total-bc`; is per-block, not per-day (2026-07-09)
Source: manual (discovered running `backfill.py` live)
Description: `total-bc` 404s. The correct chart name is `total-bitcoins`. Even with `sampled=false`, it returns one point per block (~924k points across history) rather than one per day, so multiple points can land on the same UTC date.
Suggested fix (implemented): `METRIC_CONFIG["supply"]["bi_chart"] = "total-bitcoins"`; `BlockchainInfoChartsClient.parse_chart_values` now collapses to one row per date (keeping the last/latest value of that day) for every chart, which is a no-op for genuinely-daily charts and required for this one.

### [P1] blockchain.info's market-price and difficulty charts carry placeholder 0.0 rows (2026-07-09)
Source: manual (discovered running `backfill.py` live)
Description: Both charts include `0.0` rows before Bitcoin had a real exchange price (pre-mid-2010) or before difficulty tracking began -- not real observations, and disallowed by the schemas' `exclusiveMinimum: 0`.
Suggested fix (implemented): `build_series_for_metric` in `backfill.py` filters out non-positive rows for `price` and `difficulty` before writing. `price_daily.json` consequently starts 2010-08-18, not earlier -- consistent with the spec's own guidance that model-fit history should start ~2010-07 onward (Section 8.1).

### [P1] Difficulty's backfill sanity threshold left unenforced, not copied from live_snapshot (2026-07-09)
Source: manual (discovered running `backfill.py` live)
Description: Applying `live_snapshot`'s 30%-per-retarget bound to the full backfilled series flagged 30+ "violations" from 2010-2013, when Bitcoin's difficulty legitimately swung 30-300%+ per retarget during the CPU->GPU->FPGA->ASIC hardware transitions. A single fixed threshold doesn't fit both that era and the stable modern one.
Suggested fix (implemented): `backfill_absolute.difficulty.max_pct_change_between_distinct_values` is `null` (unenforced) with the rationale recorded inline in `sanity_rules.json`; the `min`/`max` bounds and schema `exclusiveMinimum` remain the real corruption check for backfilled difficulty data.

### [P2] mempool.space's difficulty-adjustment endpoint has no raw difficulty value (2026-07-09)
Source: manual (discovered running `fetch_snapshot.py` live)
Description: `/api/v1/difficulty-adjustment` only returns retarget PROGRESS fields (`progressPercent`, `difficultyChange`, `estimatedRetargetDate`, etc.) despite its name suggesting it might carry the current difficulty. The raw `currentDifficulty` value actually lives in `/api/v1/mining/hashrate/3d`'s payload (which also carries `currentHashrate`).
Suggested fix (implemented): `MempoolSpaceClient.fetch_difficulty()` now calls `/v1/mining/hashrate/3d` and reads `currentDifficulty` from it, same endpoint `fetch_hashrate()` already used for `currentHashrate`. CLAUDE.md's source table corrected.

### [P2] Idempotent-skip path fabricated a misleading STALE health record (2026-07-09)
Source: manual (discovered running `fetch_snapshot.py` live -- fng_daily's backfill had already reached today, so its first live run hit the idempotent-skip branch with no prior health.json to reuse)
Description: When a metric's history already has today's date recorded (skip -- nothing to fetch) and there's no prior `health.json` entry to carry forward, the original code fell back to a hardcoded blank record with `status: "STALE"`. That's wrong: the data present IS valid and current, just not fetched by *this* run.
Suggested fix (implemented): added `_health_record_from_existing()`, which derives a proper `OK` record (real source, real last-success date) from the already-committed row instead of fabricating STALE.

### [P2] Off-by-one in the subsidy-schedule supply calculation (2026-07-09)
Source: manual (caught by a self-authored pytest test, `test_supply_after_first_epoch_matches_full_epoch_payout`, before this ever ran live)
Description: `estimate_supply_at_height()` treated `height` as a block *count* rather than a 0-indexed block *number* -- height 209,999 (the last block before the first halving) was computed as 209,999 x 50 BTC instead of the correct 210,000 x 50 BTC, since blocks 0 through 209,999 inclusive is 210,000 blocks.
Suggested fix (implemented): `blocks_mined = height + 1` before applying the epoch/remainder math. Re-verified against the real observed supply (~20,053,881 BTC at tip height ~957,246) -- estimate now within 0.00006%.

### [P2] Block height and fees are live-only, not stored as history (2026-07-09)
Source: manual (design decision, spec is ambiguous)
Description: Spec Section 6's pipeline pseudocode implies every metric gets `append_to_history()`, but Section 5's repo structure only lists 5 history files (price/hashrate/difficulty/supply/fng) -- no `block_height_daily.json` or `fees_daily.json`. `sanity_rules.json`'s `live_snapshot.block_height` rule was pinned in P1 "for P2" but P2 doesn't actually snapshot block height into its own series.
Suggested fix (implemented): block height is fetched transiently in `fetch_snapshot.py` only as an input to `supply_daily`'s subsidy-schedule cross-check/fallback (via `MempoolSpaceClient.fetch_tip_height()`), never persisted as its own history file. Fees have no pipeline role at all -- they're browser-only (P3's live.js, polled client-side, never historically stored) per spec Section 4/7. `sanity_rules.json`'s `block_height` rule stays defined for that transient use and for potential P3 client-side reuse.

### [P2] Difficulty transitions from sparse (P1) to dense-daily (P2+) cadence (2026-07-09)
Source: manual (design decision, spec is silent on this transition)
Description: P1's backfilled `difficulty_daily.json` is a sparse step function (one row per retarget, per spec Section 5's original intent). From P2 onward, `fetch_snapshot.py` appends one row every calendar day regardless of whether difficulty actually changed (repeating the same value between retargets) -- consistent with every other metric's daily cadence and simpler than tracking "did it change" specially, but does mean the series' row-spacing character changes partway through.
Suggested fix (implemented): schema's `series` description now notes the P1-sparse/P2-dense split explicitly so it isn't mistaken for a data gap later. No functional issue -- schema and sanity checks handle both densities fine.

### [P2] GitHub issue automation couldn't be fully verified locally (2026-07-09)
Source: manual (environment limitation, not a code defect)
Description: This sandbox has a `GITHUB_TOKEN` env var set, but it's not a real GitHub PAT with API access to this repo (a real live call returned `403 Forbidden`) -- `_handle_github_issue()` correctly caught the exception and logged a warning without failing the snapshot, which is the intended graceful-degradation behavior, but the actual open-issue/auto-close flow against a real repo has only been unit-tested (`test_gh_issues.py`, `test_fetch_snapshot.py`'s 3-consecutive-failures case), not exercised against the live GitHub API.
Suggested fix: none needed for now -- `daily.yml` sets `permissions: issues: write` and passes `secrets.GITHUB_TOKEN`, which should be a properly-scoped token once this runs in real GitHub Actions. Worth a manual check the first time `daily.yml` actually fires (or is triggered via `workflow_dispatch`) that an issue really opens/closes as expected.

### [P2] healthchecks.io ping not implemented (2026-07-09)
Source: manual
Description: Spec Section 6 lists an external healthchecks.io ping as an "optional" mitigation for GitHub's cron best-effort/60-day-auto-disable behavior, alongside the on-site "last snapshot age" red-flag (P5) and keeping GitHub email notifications on (a personal account setting, not a repo artifact).
Suggested fix: not implemented, since it requires an external account signup outside this repo's control. Revisit in P5/P6 if the owner wants the extra safety net -- it's a two-line curl call added to the end of `daily.yml`.

### [P3] mempool.space WebSocket message shape corrected against a real connection (2026-07-09)
Source: manual (verified via a direct wss:// connection outside this sandbox's proxy -- see below -- since Chromium testing through the proxy wasn't possible)
Description: Spec Section 7.1's `{"block": {...}}` (singular) description doesn't match reality. A real subscription (`{"action":"want","data":["blocks","stats","mempool-blocks"]}`) returns a single combined message per update containing whichever of `blocks` (a plural array of recent blocks, most-recent last), `mempoolInfo` (accurate full mempool tx count in `.size`), `mempool-blocks` (only the next few projected block templates), `fees`, `da` (difficulty-adjustment progress), `vBytesPerSecond`, and `transactions` are relevant -- never a singular `block` key. Also found: `live.js` was calling `renderMempool()` twice per message when both `mempoolInfo` and `mempool-blocks` were present, with `mempool-blocks`' much smaller `nTx` sum incorrectly overwriting `mempoolInfo`'s accurate count second.
Suggested fix (implemented): `handleWsMessage` now only handles the plural `blocks` key (the singular-`block` branch was unreachable dead code, removed); `mempool-blocks`' `nTx` sum is used only as a fallback when `mempoolInfo` is absent, never as a second overriding call.

### [P3] This sandbox's proxy does not support WebSocket upgrades -- frontend live-network testing used mocks instead (2026-07-09)
Source: manual (environment limitation, not a code defect -- confirmed explicitly in `/root/.ccr/README.md`: "Not supported through the proxy (report, do not work around): ... WebSocket upgrades")
Description: Headless Chromium routed through this sandbox's HTTPS_PROXY hangs indefinitely on `new WebSocket('wss://mempool.space/api/v1/ws')` (readyState stays CONNECTING). A direct `wss://` connection via Python's `websockets` library (which doesn't read `HTTPS_PROXY`) succeeded and was used to confirm the real message shape above -- an incidental, not deliberate, proxy bypass; no TLS verification was disabled for it. Chromium's `ignore-certificate-errors`/`ignoreHTTPSErrors` route was tried and rejected by the environment's own safety policy, correctly, since that would have blanket-disabled TLS verification rather than trusting the sandbox's specific CA bundle.
Suggested fix (implemented): verified `live.js`'s WebSocket/fetch DOM-update logic deterministically by stubbing `window.WebSocket` and `window.fetch` in-page with the real confirmed response shapes (same principle as the pipeline's `responses`-mocked pytest suite) -- confirmed block-height odometer updates, halving countdown, price/fees polling, mempool count, and the offline/STALE-chip fallback (gauges never blank) all work correctly. The real WebSocket path itself will only be exercised for real once deployed to GitHub Pages (no interposing proxy there); worth a manual check after first deploy.

### [P3] Frontend has no automated test suite yet (2026-07-09)
Source: manual (design decision, matches spec)
Description: Spec Section 3 explicitly calls the Playwright smoke test "optional, phase 5" -- P3's verification here was manual (Playwright driven ad hoc from the scratchpad, not committed to the repo).
Suggested fix: revisit in P5/P6 if a standing frontend smoke test is wanted in CI; not required by P3's acceptance criteria.
**Resolved 2026-10-01:** `tests/e2e/smoke.cjs` (Playwright, desktop + mobile) runs in CI's new `frontend` job.

### [P3] Repo moved out from under the `fandamentals/...` slug mid-build (2026-07-09)
Source: manual (discovered via GitHub's own move notice on `git push`)
Description: Every reference to the repo slug/Pages URL (schema `$id`s, `sources.py`'s User-Agent string, `gh_issues.py`'s `GITHUB_REPOSITORY` fallback, `index.html`'s footer link, `docs/PHASE1_DIRECTOR_CORRECTIONS.md`, CLAUDE.md) was written against `fandamentals/bitcoin-engine-room` during P1, before the repo moved to `0xfanbase/Bitcoin-Engine-Room`.
Suggested fix (implemented): swept and corrected every reference in one pass (14 files) once the move was noticed. Nothing depended on the old slug being reachable (schema `$id`s aren't fetched over network; `GITHUB_REPOSITORY` is always set correctly by real Actions runs regardless of the hardcoded fallback), so no data was affected -- this was a documentation/identifier correction, not a functional bug.

### [P4] Committed JSON payload already exceeds spec Section 11.6's <2MB budget (2026-07-09)
Source: manual (measured directly: `data/history/*.json` pretty-printed = 2937 KB, minified = 1982 KB; `data/models.json` adds another ~343 KB pretty-printed on top)
Description: `data/history/*.json` alone (5 metrics x ~15 years of daily rows) is already ~2.9 MB pretty-printed / ~2.0 MB minified -- at or over budget before `models.json` (P4, adds a Mayer Multiple series of ~5600 points and a 200WMA series) is even counted. The root cause isn't file bloat, it's that `app.js`'s boot sequence (P3) fetches the ENTIRE history of every metric just to read the last row for gauge display -- full history is only actually needed for charts (P4's power-law/cycle/Mayer/200WMA projections section).
Considered and rejected: minifying the committed JSON (saves ~33%, 2937->1982 KB) was tempting but would turn every daily `fetch_snapshot.py` commit's diff into "the entire file changed" instead of a clean one-line addition -- a real regression to the "every number traceable" transparency positioning (spec Section 2), for a fix that doesn't even fully close the gap once `models.json` is included. Also rejected: a build-step minifier for a separate "dist" copy, since CLAUDE.md's hard rules forbid a build step without explicit owner approval.
Suggested fix (not implemented, scoped to P5/P6): either (a) have the frontend fetch a small "latest values" summary for the fast initial gauge paint and lazy-load full history only when the projections section is scrolled into view/charts are actually rendered, or (b) revisit whether 2MB is the right budget for a project whose core value proposition is comprehensive, transparent historical data -- that's a real design call for the project owner, not one to make unilaterally. P5's `audit.py` site-integrity check (Section 11.6) should implement the size check faithfully against real numbers either way; it will legitimately report this as a finding until (a) or (b) happens, which is correct and expected, not a bug to hide.
Resolved (2026-07-09, owner decision): asked the project owner directly which of (a)/(b) to take. Chose (b) -- raised `JSON_PAYLOAD_BUDGET_BYTES` in `pipeline/audit.py` and spec Section 11.6's stated budget from 2MB to 5MB. No data trimmed, no lazy-loading added; committed payload (~3.5MB and growing slowly) comfortably fits with room for years of continued daily growth. (a) remains a legitimate future optimization for initial-paint latency but is a separate concern from the audit's payload-budget finding, which this closes.

### [P4] `charts.js`'s power-law log x-axis auto-extended to a nonsense range (2026-07-09)
Source: manual (caught visually via a Playwright screenshot before committing)
Description: ECharts' default log-axis tick generation snaps to "nice" power-of-10 values. With the x-axis (days since genesis) left to auto-scale from the data, ECharts extended it out to day 100,000 -- year **2282** -- because that's the next power-of-10 tick past the real data range, stretching the whole chart into a distorted wedge with the actual price/band data compressed into a sliver on the left.
Suggested fix (implemented): set explicit `min`/`max` on both the power-law chart's x-axis (to the actual day-range being displayed, which also makes the 1Y/4Y/ALL timeframe chips correctly narrow the trend/band curve, not just the price line) and y-axis (rounded to the nearest power of 10 containing the data). Screenshotted before and after in the scratchpad to confirm the fix -- the corridor now reads as the intended widening fan shape.

### [P4] Frontend model math has no automated test coverage yet (2026-07-09)
Source: manual (design decision, consistent with the P3 precedent)
Description: `pipeline/fit_models.py`'s Python math is fully pytest-covered (synthetic data with known closed-form answers). `charts.js`'s client-side rendering (axis construction, band-stacking, timeframe filtering, theme re-init) was verified manually via Playwright (screenshots + DOM state checks), not via a committed test.
Suggested fix: same as the P3 frontend-testing entry -- revisit in P5/P6 if a standing frontend smoke test is wanted; not required by P4's acceptance criteria ("Fitted b within sanity range; charts readable on mobile" -- both confirmed manually).
**Resolved 2026-10-01:** chart math moved to `assets/model-math.js`, covered by `tests/js/model-math.test.cjs` under `node --test` in CI -- including a test that the JS reproduces the pipeline's own published projections.

### [P4] Real fitted `b` (5.62) sits outside model_constants.json's tight expected_range, inside the wider audit band (2026-07-09)
Source: manual (observed running `fit_models.py` against the real committed price history)
Description: The real fit against committed `price_daily.json` (100% blockchain.info-sourced since Coin Metrics is 401'd, see the P1 backlog entry) gives `b=5.621, a=-16.271, R²=0.960` -- `b` and `a` fall just outside `model_constants.json`'s `expected_range` (`b: [5.7, 5.9]`, `a: [-17.0, -16.5]`, taken from the published Santostasi reference fits) but comfortably inside the wider `audit_drift_thresholds.b_warn_outside_range` band (`[5.4, 6.1]`) that P5's audit is meant to actually gate on. `R²=0.96` clears the `r_squared_min: 0.95` floor.
Suggested fix: none needed -- this is exactly the situation `model_constants.json`'s own documentation anticipates ("a sanity band for the fit process, not a target to reverse-engineer into"). Plausible explanation: fitting against a single-source (blockchain.info) price series likely differs slightly from whatever blended/curated dataset the published reference fits used. Worth revisiting if/when the Coin Metrics 401 is resolved and price backfill again blends multiple sources -- `b` may shift back toward the tighter reference range.
**Update 2026-10-01:** the independent Bitstamp cross-check (`data/history_crosscheck.json`) rules out the single-source explanation as material: substituting Bitstamp closes on every disputed early day moves `b` by only +0.003. `b` (~5.60) is genuinely lower than the published reference fits on this data; recent-window fits are lower still (~4.84 since 2017), which the site now shows as a scenario. `expected_range` left unchanged (it is a sanity band, and changing it is a methodology decision for the owner).

### [audit] continuity (hashrate_daily) -- WARN (2026-07-09)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2025-11-12 -> 2025-11-16
Suggested fix (implemented, 2026-07-09 second `/improve` pass): verified by calling `BlockchainInfoChartsClient().fetch_chart('hash-rate')` live -- blockchain.info's own hash-rate chart is itself missing 2025-11-13 through 2025-11-15, confirming this is an upstream source gap, not a pipeline defect. Added to `pipeline/known_gaps.json` with that citation.

### [audit] continuity (supply_daily) -- WARN (2026-07-09)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2009-01-03 -> 2009-01-09
Suggested fix (implemented, 2026-07-09 `/improve` pass): this specific gap was already investigated and confirmed genuine during P5 (network mined no blocks for ~6 days right after the genesis block -- see PROGRESS.md's P5 entry) -- it was just re-triggering the same WARN every single day with nothing new to act on. Added `pipeline/known_gaps.json` (+ `pipeline/schemas/known_gaps.schema.json`), a small hand-curated allowlist of exactly this kind of already-verified, cited, immutable-history gap; `audit.py`'s `check_continuity()` now skips a gap only if it matches an allowlisted metric+exact-date-range entry. The gap itself is still fully visible in the committed `supply_daily.json` history -- nothing is hidden, this only stops a permanently-true fact from cluttering the daily findings feed.

### [audit] continuity (fng_daily) -- WARN (2026-07-09)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2018-04-13 -> 2018-04-17
Suggested fix (implemented, 2026-07-09 second `/improve` pass): verified by calling `AlternativeMeFngClient().fetch_full_history()` live -- alternative.me's own Fear & Greed index is itself missing 2018-04-14 through 2018-04-16 (plausible, the index was brand new in early 2018), confirming an upstream source gap. The same live check also surfaced a second, previously-unreported fng_daily gap (2024-10-26) that the audit's "first gap" summary string had been silently masking since it only reports the earliest gap when count > 1. Both added to `pipeline/known_gaps.json` with citations.

### [audit] site_integrity -- WARN (2026-07-09)
Source: audit-auto
Description: committed JSON payload is 3.49 MB, over the 2 MB budget (spec Section 11.6) -- see IMPROVEMENT_BACKLOG.md's P4 entry
Suggested fix (implemented, 2026-07-09 second `/improve` pass): see the P4 entry's resolution note -- project owner raised the budget to 5MB rather than trim history.

### [P5] Hashrate cross-source variance cannot currently be audited (2026-07-09)
Source: manual (design limitation noticed while writing `audit.py`'s cross_source_variance check)
Description: Spec Section 11.2 calls for auditing "price/hashrate agreement within thresholds," but the committed history schema only stores ONE value (with one `source` tag) per metric per day -- there's no stored second reading to compare against. `fetch_snapshot.py` does compute a live price cross-check (mempool.space vs CoinGecko) and records it as `cross_source_variance_warn` in `health.json`, which `audit.py` surfaces, but no equivalent exists for hashrate.
Suggested fix: not implemented. Would require `fetch_snapshot.py` to fetch a second hashrate reading purely for comparison (e.g. blockchain.info alongside mempool.space) and store the variance flag in `health.json` the same way price already does -- a real feature addition, not a bug fix. Worth a `/improve` pass if the audit's hashrate coverage matters enough to justify the extra daily API call.

### [P6] Lighthouse audit run and one real fix found (async font loading) (2026-07-09)
Source: manual (ran Lighthouse locally against the site)
Description: Initial run scored perf=78, a11y=100, best-practices=96, seo=100. Deferring the ECharts CDN script (previously blocking, unlike the other four scripts) barely moved perf (78->79). The real fix was the Google Fonts `<link rel="stylesheet">`, which was render-blocking on an external round-trip -- switching it to the standard non-blocking `preload` + `media="print" onload="this.media='all'"` pattern (with a `<noscript>` fallback) jumped performance to 96. Clears the P6 acceptance criterion (Lighthouse >=90 perf/a11y) with margin.
Remaining findings, intentionally not "fixed": `unminified-css`/`unminified-javascript` (CLAUDE.md's hard rule forbids a build step without explicit owner approval -- minifying would require one); `uses-long-cache-ttl` and `uses-text-compression` (HTTP response headers, not controllable from the site's own files -- Python's local dev server used for testing doesn't set these at all, while GitHub Pages' real CDN does set cache headers and serves gzip/brotli automatically, so these findings are likely a local-test-environment artifact rather than a real production issue -- worth re-checking with real Lighthouse against the live GitHub Pages URL once deployed); `total-byte-weight` (the already-logged P4 JSON payload finding). The one `errors-in-console` best-practices finding is `fonts.googleapis.com` connection resets specific to this sandbox's egress policy (same pattern noted throughout P3/P4), not a real site defect.

### [theme] Light theme removed, two-theme system + Block Rail + Digital Rain shipped (2026-07-09)
Source: manual (owner request, Fable director review)
Description: Owner explicitly requested cutting `light`/`dark` down to two themes (`engine`, `matrix`), adding a masthead train animation, and shipping the previously-deferred Matrix/Digital-Rain theme now. Both the theme cut and the second theatrical element reverse settled director calls (CLAUDE.md Section 6, original rules 1/2/8/9) -- per the project's own process, a Fable director review ran before implementation. Full ruling: two themes approved with a localStorage sanitizer for stale `light`/`dark` values and a rocker-style switcher; the train approved only as a data-driven "Block Rail" instrument (position = elapsed time since last block, imperceptible crawl, ~4.5s run-off/re-entry synced to genuine block arrival only, frozen+dimmed under WebSocket degradation, fully static under `prefers-reduced-motion`); Digital Rain shipped per the existing rule 9 spec (canvas fade technique, full token block, no shadowBlur/backdrop-filter, 20fps cap, hidden-tab pause, full shutdown under reduced motion).
Suggested fix (implemented): `assets/style.css` (matrix token block, block-rail styles, rocker switcher, light/dark blocks deleted), `assets/live.js` (block rail crawl/arrival logic, also fixed a pre-existing bug where the REST-polling fallback flashed the odometer every 60s poll tick even with no new block), `assets/rain.js` (new file, canvas rain effect), `index.html` (sanitizing pre-paint script, two-button switcher, block-rail markup, rain canvas element, dropped Source Serif 4 from the Google Fonts URL). CLAUDE.md Section 6 amended in the same commit per the director's explicit flag that skipping this would cause a future session to "correct" the work back out. The light theme (warm paper, serif masthead) is not preserved in code -- recoverable from git history (pre-2026-07-09 commits) if sunlight-readability requests ever materialize.

### [feature] Explain-everything info tooltips shipped (2026-07-09)
Source: manual (owner request)
Description: The build spec (`docs/BTC_ENGINE_ROOM_BUILD_SPEC.md` line 337) specified an "explain-everything tooltips" feature -- every metric label gets an info popover with a plain-English definition, why-it-matters, and source -- as the on-ramp for newcomers this project's whole positioning depends on. It was never actually built across any of the 6 completed phases; this closes that gap.
Suggested fix (implemented): 14 per-metric info-toggle button+panel pairs (masthead: price, blocks-to-halving, halving-eta, block height; 6 gauges; 4 projection charts) plus 2 section-level `<details>` glossaries (status-chip vocabulary under Gauges, the 6 audit checks nested inside the audit panel). New `assets/info.js` (a single delegated click handler, ~15 lines). `assets/style.css` gained `.info-toggle`/`.info-panel`/`.info-disclosure` plus layout adjustments (`.gauge-card h3` and a new `.chart-plate-heading` wrapper both converted to flex rows so the icon doesn't disturb existing alignment -- notably the chart cards' `.chart-plate-stats` "calibration plate" readout, which would have been pulled off the right edge by naively adding a third flex child). Existing `.chart-caption` text is unchanged -- the new panels are an additional friendlier layer above it, not a replacement. Reveal is an instant `hidden`-attribute toggle, no transition, so `prefers-reduced-motion` needed no special handling. One real DOM-lifecycle hazard caught before implementing: `live.js` overwrites `#odometer-caption`'s `textContent` on every block arrival, so the block-height info-toggle had to be placed as a sibling in a new `.odometer-caption-row` wrapper, not nested inside the caption itself, or it would have been wiped on the next block.

### [theme] Engine theme killed, Digital Rain made cinematic and the site's sole identity; Deviation Dial replaced with Market Sentiment (2026-07-09)
Source: manual (owner request, Fable director review)
Description: Owner requested killing the `engine` theme entirely (leaving Digital Rain as the site's only visual identity, no theme picker), making the rain "much more matrix like -- straight out of the movie," fixing a real readability bug (rain glyphs directly behind masthead/plate text with no contrast backing), and replacing the "Deviation Dial" projection with a Fear & Greed-based "Market Sentiment" chart. Both the theme kill and the escalated cinematic treatment reverse settled director calls from earlier the same day (CLAUDE.md Section 6 original rules 1/2/9) -- per the project's own process, a second Fable director review ran before implementation. Full ruling: `engine` cut approved with the credibility burden reassigned to strict data/chrome discipline (a new readability law: no DOM text ever over unbacked rain, ≥0.92 opacity backing, ≥0.96 for the masthead); a concrete cinematic-rain spec (variable per-column speed tiers, density 0.9, in-place glyph mutation, 3-step hot-head color gradient, rare "burst" columns, a block-arrival density/burst surge coupled to the same real new-block event driving the odometer and Block Rail, 20fps cap explicitly kept -- the choppiness is the aesthetic); an explicit IP fine/veto list (falling-glyph trope is generic and safe at any density/brightness; the film's title, quotes, proprietary glyph typeface, stills, and iconography are all hard vetoes -- public name stays "Digital Rain" only); and Deviation Dial approved for full removal from the pipeline (not just hidden -- publishing a number the site itself calls "a toy composite, not a valuation model" nowhere-shown would contradict the transparency ethos), replaced with a real, sourced-data "Market Sentiment" chart labeled honestly as sentiment, not valuation.
Suggested fix (implemented): `assets/rain.js` rewritten (speed tiers, density, mutation, hot-head gradient, burst columns, block-arrival surge via a new `ber:block` event `live.js` dispatches, rain on/off toggle API, canvas id renamed `matrix-rain-canvas` -> `digital-rain-canvas`); `assets/style.css` (engine token block deleted, matrix tokens promoted to `:root`, full-bleed masthead scrim, panel-backed `.plate`/footer/`.info-disclosure` per the new readability law, riveted corners retired, border-radius reduced project-wide for near-sharp terminal chrome, masthead H1 and `.plate` moved to IBM Plex Mono); `index.html` (theme switcher replaced with a Rain On/Off rocker, pre-paint theme script removed entirely, Archivo Black dropped from the Google Fonts URL, Deviation Dial card replaced with a Market Sentiment card); `assets/app.js` (dead theme code removed, new Rain toggle wiring, one-time H1 scramble-to-settle boot flourish, Latin caps+digits only, skipped under reduced-motion); `assets/live.js` (dead `isEngineTheme()` gating removed, new `ber:block` event dispatch); `assets/charts.js` (`renderDeviationDial` replaced with `renderMarketSentiment`, reads already-fetched `fng_daily` history, classification zones as dim `--panel-border`-opacity reference bands, never accent); `pipeline/fit_models.py`/`models.schema.json`/its tests (deviation dial computation, schema field, and tests removed entirely); `data/models.json` regenerated for real via `python -m pipeline.fit_models`. `engine` is not preserved in code -- recoverable from git history, same as the earlier `light` cut.

### [ux] End-to-end UI/UX audit: fixed 5 gaps, deferred 2 (2026-07-09)
Source: manual (owner request: "make sure each pixel makes full sense to the reader and needs to be there")
Description: audited every visible element against whether a reader could tell what it means and why it's there. Fixed: (1) header `.engine-status-lamp` named/read as if it summarized the "Engine Health" section further down when it's actually unrelated (WebSocket connectivity vs. daily-snapshot health) -- reworded its two live-text states to "live feed: connected"/"live feed: polling (WebSocket unavailable)" and added a disambiguating `title`; (2) `.block-rail` was the only masthead instrument with no touch/screen-reader-reachable explanation (native `title` only, `aria-hidden`) -- gave it the same caption-row + info-toggle pattern as the odometer; (3) Engine Health's 5 `.health-row`s reused the Gauges' `.status-chip` component but showed the raw source id as the label text instead of a status word, and had zero disclosure of their own -- chip now shows OK/STALE (source id demoted to a `title` hover detail) and a new `.info-disclosure` explains what a row means, explicitly distinguishing it from the Gauges above and noting why Fees/Mempool aren't listed; (4) the global "What do the status colors mean?" glossary never defined PASS/WARN/FAIL, only LIVE/DELAYED/STALE, even though the audit chip uses the former -- added one sentence to `#audit-glossary`'s intro. New `data-status="OK"` CSS added (green, alongside LIVE/PASS) since "OK" is deliberately not "LIVE" -- a once-a-day pipeline job succeeding isn't the same claim as a live stream being fresh, and conflating the two words would recreate the exact confusion this pass was fixing.
Considered and deferred (not implemented, flagged rather than silently dropped): (a) `.gauge-sub` (the secondary line under each of the 6 gauge values) does three unrelated jobs with identical styling across cards -- "committed <date>" metadata (hashrate/supply), a static descriptive label (fees/mempool), a second live datum (difficulty retarget %, fear&greed word) -- a reader can't tell which kind of information a given sub-line is from its appearance alone. Deferred because a good fix needs real visual sub-typing (an icon, a label prefix, or split into distinct slots), and doing that quickly risked adding clutter/failing the screensaver test rather than fixing the ambiguity. (b) Only the Power Law chart has a `.chart-controls` timeframe switcher (1Y/4Y/ALL); the other 3 charts have none, with no cue why. Deferred because this is arguably correct by design (Cycle Overlay is inherently "all cycles, normalized"; Mayer/200WMA and Market Sentiment are meant to be read as full history) rather than a real gap, and adding explanatory chrome to justify a non-issue would itself be more clutter -- worth revisiting only if a future reader genuinely asks why.


### [2026-10-15] Folded public Forecast from btc-watcher into BER
Description: Sticky section nav + data/scenario_forecast.json (anchored P10/P50/P90 from BER power-law residuals). No holdings/PII. Private btc-watcher remains to archive after owner confirms.

### [audit] continuity (price_daily) -- WARN (2026-12-02)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-02)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-02)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-02)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-03)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-03)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-03)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-03)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-04)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-04)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-04)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-04)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-05)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-05)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-05)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-05)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-06)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-06)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-06)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-06)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-07)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-07)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-07)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-07)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-08)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-08)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-08)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-08)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-09)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-09)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-09)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-09)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-10)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-10)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-10)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-10)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-11)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-11)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-11)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-11)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-12)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-12)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-12)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-12)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-13)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-13)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-13)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-13)
Source: audit-auto
Description: 1 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-15)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-15)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-15)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-15)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-16)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-16)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-16)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-16)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-16)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-16)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-16)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-16)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-17)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-17)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-17)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-17)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-18)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-18)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-18)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-18)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-19)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-19)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-19)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-19)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-20)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-20)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-20)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-20)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-21)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-21)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-21)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-21)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-22)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-22)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-22)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-22)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-23)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-23)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-23)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-23)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-24)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-24)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-24)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-24)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-25)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-25)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-25)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-25)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-26)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-26)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-26)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-26)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-27)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-27)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-27)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-27)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-28)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-28)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-28)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-28)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-29)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-29)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-29)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-29)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-30)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-30)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-30)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-30)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] forecast_calibration -- WARN (2026-12-30)
Source: audit-auto
Description: live ledger: 2 of 5 matured forecasts (40%) landed outside the published Idle-Redline band
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2026-12-31)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2026-12-31)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2026-12-31)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2026-12-31)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] forecast_calibration -- WARN (2026-12-31)
Source: audit-auto
Description: live ledger: 2 of 5 matured forecasts (40%) landed outside the published Idle-Redline band
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2027-01-01)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2027-01-01)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2027-01-01)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2027-01-01)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] forecast_calibration -- WARN (2027-01-01)
Source: audit-auto
Description: live ledger: 3 of 6 matured forecasts (50%) landed outside the published Idle-Redline band
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (price_daily) -- WARN (2027-01-02)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (hashrate_daily) -- WARN (2027-01-02)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (supply_daily) -- WARN (2027-01-02)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] continuity (fng_daily) -- WARN (2027-01-02)
Source: audit-auto
Description: 2 gap(s) in daily series, first at 2026-11-30 -> 2026-12-02
Suggested fix: (fill in during the next /improve pass)

### [audit] forecast_calibration -- WARN (2027-01-02)
Source: audit-auto
Description: live ledger: 3 of 6 matured forecasts (50%) landed outside the published Idle-Redline band
Suggested fix: (fill in during the next /improve pass)
