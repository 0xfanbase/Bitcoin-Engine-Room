"""Model fitting (P4): power law corridor, 4-year cycle overlay, Mayer
Multiple, and 200-week moving average.

Refits daily from data/history/price_daily.json; writes data/models.json.
Methodology (fit window, sampling, weighting) is pinned in
pipeline/model_constants.json / MODEL_METHODOLOGY.md -- see those before
changing any formula here, and update both together if you do (a
methodology change is not a routine data update).

Explicitly skips Stock-to-Flow per spec Section 8.6.

Run as a module from the repo root: `python -m pipeline.fit_models`.
"""

from __future__ import annotations

import bisect
import json
import math
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import jsonschema
import numpy as np

from pipeline import forecast

REPO_ROOT = Path(__file__).resolve().parent.parent
PRICE_HISTORY_PATH = REPO_ROOT / "data" / "history" / "price_daily.json"
MODEL_CONSTANTS_PATH = REPO_ROOT / "pipeline" / "model_constants.json"
MODELS_OUT_PATH = REPO_ROOT / "data" / "models.json"
SCHEMA_PATH = REPO_ROOT / "pipeline" / "schemas" / "models.schema.json"

PROJECTION_YEARS = [2027, 2028, 2030, 2035]
FAN_END_DATE = date(2035, 12, 31)
FAN_POINTS = 40

# Defaults for model_constants.json -> "honesty" (Phases B-D, 2026-10-01).
# The committed constants file pins these; the defaults only exist so unit
# tests with minimal synthetic constants still exercise the full path.
HONESTY_DEFAULTS = {
    "band_quantiles": {"outer": [0.025, 0.975], "inner": [0.16, 0.84]},
    "bootstrap": {"block_days": 730, "reps": 300, "seed": 42, "percentiles": [5, 50, 95]},
    "realtime_z_start_date": "2013-01-01",
    "scenario_fit_start_date": "2017-01-01",
    "short_term": {"sample_days": 30, "steps": 12},
}


def honesty_constants(constants: dict) -> dict:
    merged = dict(HONESTY_DEFAULTS)
    merged.update(constants.get("honesty", {}))
    return merged
MAYER_WINDOW_DAYS = 200
WMA_WINDOW_WEEKS = 200


def load_json(path: Path) -> dict:
    with open(path) as f:
        return json.load(f)


def write_json(path: Path, data: dict) -> None:
    with open(path, "w") as f:
        json.dump(data, f, indent=2, allow_nan=False)
        f.write("\n")


def _parse_date(s: str) -> date:
    return date.fromisoformat(s)


def _days_since_genesis(d: date, genesis: date) -> int:
    return (d - genesis).days


# --------------------------------------------------------------------------
# Cycle tops (owner request 2026-07-26: a grounded counterweight to the
# corridor's long-run upward curve, without fitting a second, fragile model
# through only a handful of points -- rejected explicitly, see
# MODEL_METHODOLOGY.md and IMPROVEMENT_BACKLOG.md. Every point here is scored
# against the SAME power-law fit already used for Idle/Cruise/Redline; no
# independent curve is fit through the tops. Marker admission is a fixed,
# mechanical rule -- see compute_cycle_tops -- specifically so no one top gets
# hand-picked over another one an equally valid rule would also admit.)
# --------------------------------------------------------------------------


def identify_cycle_tops(price_series: list[dict], drawdown_confirm_pct: float, recovery_confirm_pct: float) -> list[dict]:
    """ZigZag swing detection over the full chronological price series.

    A running high is confirmed a cycle top once price later falls
    `drawdown_confirm_pct` from it; a running low is confirmed a bottom once
    price later rises `recovery_confirm_pct` from it (resuming the search for
    the next top). If the series ends still tracking an unconfirmed running
    high, that high is returned too, flagged `confirmed: False` -- the
    current cycle may not be over yet, and silently omitting it would hide
    exactly the kind of in-progress data point this site's transparency
    stance requires showing. Deliberately returns only `date`/`price`/
    `confirmed` -- era membership and any "how far has it fallen" figure are
    the caller's job (`compute_cycle_tops`), since this function has no idea
    what a "halving era" is and shouldn't need to.
    """
    if not price_series:
        return []

    tops: list[dict] = []
    seeking_top = True
    extreme = price_series[0]

    for row in price_series[1:]:
        if seeking_top:
            if row["value"] >= extreme["value"]:
                extreme = row
            elif 1.0 - row["value"] / extreme["value"] >= drawdown_confirm_pct:
                tops.append({"date": extreme["date"], "price": extreme["value"], "confirmed": True})
                seeking_top = False
                extreme = row
        else:
            if row["value"] <= extreme["value"]:
                extreme = row
            elif row["value"] / extreme["value"] - 1.0 >= recovery_confirm_pct:
                seeking_top = True
                extreme = row

    if seeking_top:
        tops.append({"date": extreme["date"], "price": extreme["value"], "confirmed": False})

    return tops


def _sigma_vs_trend(d: int, price: float, a: float, b: float, sigma: float) -> float:
    trend_log10 = a + b * math.log10(d)
    return (math.log10(price) - trend_log10) / sigma if sigma else 0.0


def _era_slices(price_series: list[dict], halving_dates: list[date]) -> list[tuple[date | None, date | None, list[dict]]]:
    """[(era_start|None, era_end|None, rows), ...], one slice per halving era
    plus the pre-first-halving era (None start) and the current, still-open
    era (None end) -- symmetrical with compute_cycle_overlay's own
    halving-anchored epochs, just extended backward to cover 2011's cycle top,
    which predates every halving and would otherwise belong to no era."""
    bounds = [None, *halving_dates, None]
    slices = []
    for era_start, era_end in zip(bounds, bounds[1:]):
        rows = [
            row
            for row in price_series
            if (era_start is None or _parse_date(row["date"]) >= era_start)
            and (era_end is None or _parse_date(row["date"]) < era_end)
        ]
        if rows:
            slices.append((era_start, era_end, rows))
    return slices


def compute_cycle_tops(price_series: list[dict], constants: dict, genesis: date, a: float, b: float, sigma: float) -> list[dict]:
    """Admits a marker only through a stated, mechanical rule -- never
    hand-picked (see MODEL_METHODOLOGY.md):

    (i) every drawdown/recovery-confirmed cycle top (`identify_cycle_tops`),
        kind "confirmed_top"; its unconfirmed remainder (the ZigZag
        algorithm's own currently-tracked running high, wherever it's dated)
        is kind "unconfirmed_top", or "current_era_high" specifically when
        that date falls in the still-open era -- these are NOT the same
        claim: an old, not-yet-70%-crashed high sitting in a closed era is a
        different fact than "the current era's own high so far."
    (ii) each halving era's own highest sigma-vs-trend excursion, when that's
         a date not already admitted by (i) for the same era;
    (iii) the current, still-open era's highest CLOSE (raw price, not sigma)
          to date, kind "current_era_high", when that's a date not already
          admitted above.

    Every point is scored against THIS SAME power-law fit's a/b/sigma -- no
    independent curve is fit through the tops. Where two rules disagree about
    the same era (e.g. the drawdown-confirmed top isn't also that era's peak
    sigma reading), BOTH points are kept: resolving that by fiat would be
    exactly the cherry-picking this method exists to avoid.

    Every entry with `confirmed: False` carries `drawdown_so_far_pct` --
    computed once, uniformly, here, regardless of which rule admitted it, so
    the frontend never has to guess whether a given kind happens to carry the
    field (a prior version attached it only on the ZigZag path, which could
    render "-undefined% so far" for an era-loop-admitted point).
    """
    pl = constants["power_law"]
    drawdown_pct = pl.get("cycle_top_drawdown_confirm_pct", 0.70)
    recovery_pct = pl.get("cycle_top_recovery_confirm_pct", 0.50)
    halving_dates = [_parse_date(d) for d in constants["cycle_overlay"]["halving_dates"]]
    era_slices = _era_slices(price_series, halving_dates)
    # The open era is always the LAST slice (_era_slices' bounds always end in
    # None) -- None here means "no lower bound", i.e. treat everything as
    # open if there are no eras at all (degenerate, empty-input case).
    open_era_start = era_slices[-1][0] if era_slices else None
    last_price = price_series[-1]["value"] if price_series else None

    def sigma_of(row: dict) -> float:
        d = _days_since_genesis(_parse_date(row["date"]), genesis)
        return _sigma_vs_trend(d, row["value"], a, b, sigma)

    def make_entry(row: dict, kind: str, confirmed: bool) -> dict:
        entry = {
            "date": row["date"],
            "price": row["value"],
            "sigma_vs_trend": round(sigma_of(row), 4),
            "kind": kind,
            "confirmed": confirmed,
        }
        if not confirmed and last_price is not None:
            entry["drawdown_so_far_pct"] = round((1.0 - last_price / row["value"]) * 100.0, 2)
        return entry

    by_date: dict[str, dict] = {}

    for top in identify_cycle_tops(price_series, drawdown_pct, recovery_pct):
        row = {"date": top["date"], "value": top["price"]}
        if top["confirmed"]:
            by_date[top["date"]] = make_entry(row, "confirmed_top", True)
        else:
            in_open_era = open_era_start is None or _parse_date(top["date"]) >= open_era_start
            by_date[top["date"]] = make_entry(row, "current_era_high" if in_open_era else "unconfirmed_top", False)

    for era_start, era_end, rows in era_slices:
        era_max_sigma_row = max(rows, key=sigma_of)
        if era_max_sigma_row["date"] not in by_date:
            by_date[era_max_sigma_row["date"]] = make_entry(era_max_sigma_row, "era_max_sigma", era_end is not None)

        if era_end is None:  # the current, open era
            era_max_price_row = max(rows, key=lambda r: r["value"])
            if era_max_price_row["date"] not in by_date:
                by_date[era_max_price_row["date"]] = make_entry(era_max_price_row, "current_era_high", False)

    return sorted(by_date.values(), key=lambda e: e["date"])


def cycle_top_era_maxima(price_series: list[dict], constants: dict, genesis: date, a: float, b: float, sigma: float) -> list[dict]:
    """Each halving era's own single highest sigma-vs-trend excursion, oldest
    first, current (open) era last -- `{date, sigma_vs_trend}`, not a bare
    number: site copy needs the DATE this value actually occurred on (e.g. to
    say "since 2011"), and that date is not reliably the same as any other
    entry's date (the era's confirmed top and its peak-sigma reading can be,
    and in the real committed history are, different days). Site copy claims
    each era topping lower than the last only when this sequence's
    `sigma_vs_trend` values are actually non-increasing -- an observed
    pattern in past data, not a rule, and nothing here assumes it holds; the
    frontend checks it fresh against whatever this returns."""
    halving_dates = [_parse_date(d) for d in constants["cycle_overlay"]["halving_dates"]]

    def sigma_of(row: dict) -> float:
        d = _days_since_genesis(_parse_date(row["date"]), genesis)
        return _sigma_vs_trend(d, row["value"], a, b, sigma)

    maxima = []
    for _era_start, _era_end, rows in _era_slices(price_series, halving_dates):
        row = max(rows, key=sigma_of)
        maxima.append({"date": row["date"], "sigma_vs_trend": round(sigma_of(row), 4)})
    return maxima


# --------------------------------------------------------------------------
# Power law corridor (spec Section 8.1)
# --------------------------------------------------------------------------


def fit_power_law(price_series: list[dict], constants: dict, previous_models: dict | None) -> dict:
    pl = constants["power_law"]
    genesis = _parse_date(pl["genesis_date"])
    fit_start = _parse_date(pl["fit_start_date"])

    fit_rows = [row for row in price_series if _parse_date(row["date"]) >= fit_start]
    days = np.array([_days_since_genesis(_parse_date(r["date"]), genesis) for r in fit_rows], dtype=float)
    prices = np.array([r["value"] for r in fit_rows], dtype=float)

    x = np.log10(days)
    y = np.log10(prices)

    b, a = np.polyfit(x, y, 1)  # y = b*x + a, matching log10(price) = a + b*log10(d)

    predicted = a + b * x
    residuals = y - predicted
    sigma = float(np.std(residuals, ddof=1))
    ss_res = float(np.sum(residuals**2))
    ss_tot = float(np.sum((y - np.mean(y)) ** 2))
    r_squared = 1.0 - ss_res / ss_tot

    last_row = fit_rows[-1]
    last_date = _parse_date(last_row["date"])
    last_d = _days_since_genesis(last_date, genesis)
    last_predicted_log10 = a + b * math.log10(last_d)
    last_actual_log10 = math.log10(last_row["value"])
    last_residual = last_actual_log10 - last_predicted_log10
    z_score = last_residual / sigma if sigma else 0.0
    trend_price = 10 ** last_predicted_log10
    deviation_pct = (last_row["value"] / trend_price - 1.0) * 100.0

    residual_percentile = float(np.mean(residuals <= last_residual) * 100.0)

    hc = honesty_constants(constants)
    outer_q = hc["band_quantiles"]["outer"]
    inner_q = hc["band_quantiles"]["inner"]
    outer_lo, outer_hi = forecast.residual_quantiles(residuals, outer_q)
    inner_lo, inner_hi = forecast.residual_quantiles(residuals, inner_q)

    bs = hc["bootstrap"]
    boot = forecast.bootstrap_trend(x, y, block_days=bs["block_days"], reps=bs["reps"], seed=bs["seed"])
    p_lo, p_mid, p_hi = bs["percentiles"]

    def trend_pcts(day: float) -> tuple[float, float, float]:
        t = boot[:, 0] + boot[:, 1] * math.log10(day)
        lo, mid, hi = np.percentile(t, [p_lo, p_mid, p_hi])
        return float(lo), float(mid), float(hi)

    projections = []
    for year in PROJECTION_YEARS:
        target = date(year, 1, 1)
        d = _days_since_genesis(target, genesis)
        trend_log10 = a + b * math.log10(d)
        t_lo, _t_mid, t_hi = trend_pcts(d)
        projections.append(
            {
                "date": target.isoformat(),
                "floor": round(10 ** (trend_log10 + outer_lo), 2),
                "inner_low": round(10 ** (trend_log10 + inner_lo), 2),
                "trend": round(10**trend_log10, 2),
                "inner_high": round(10 ** (trend_log10 + inner_hi), 2),
                "ceiling": round(10 ** (trend_log10 + outer_hi), 2),
                "trend_low": round(10**t_lo, 2),
                "trend_high": round(10**t_hi, 2),
            }
        )

    fan = []
    fan_start = float(last_d)
    fan_end = float(_days_since_genesis(FAN_END_DATE, genesis))
    for i in range(FAN_POINTS + 1):
        day = fan_start * (fan_end / fan_start) ** (i / FAN_POINTS)
        t_lo, t_mid, t_hi = trend_pcts(day)
        fan.append({"day": round(day, 2), "low": round(t_lo, 6), "mid": round(t_mid, 6), "high": round(t_hi, 6)})

    scenario = _fit_scenario(fit_rows, genesis, hc["scenario_fit_start_date"])
    short_term = _short_term_path(residuals, last_date, last_d, a, b, hc["short_term"])
    realtime_z = _realtime_z_series(fit_rows, genesis, hc["realtime_z_start_date"])

    previous_params = None
    if previous_models and previous_models.get("power_law", {}).get("params"):
        previous_params = previous_models["power_law"]["params"]

    cycle_tops = compute_cycle_tops(price_series, constants, genesis, a, b, sigma)
    era_maxima = cycle_top_era_maxima(price_series, constants, genesis, a, b, sigma)

    return {
        "params": {
            "a": round(float(a), 6),
            "b": round(float(b), 6),
            "r_squared": round(r_squared, 6),
            "sigma": round(sigma, 6),
            "fit_start_date": fit_start.isoformat(),
            "genesis_date": genesis.isoformat(),
            "n_points": len(fit_rows),
        },
        "previous_params": previous_params,
        "current": {
            "date": last_date.isoformat(),
            "price": last_row["value"],
            "trend_price": round(trend_price, 2),
            "deviation_pct": round(deviation_pct, 2),
            "z_score": round(z_score, 4),
            "residual_percentile": round(residual_percentile, 2),
        },
        "bands": {
            "floor_label": "Idle",
            "trend_label": "Cruise",
            "ceiling_label": "Redline",
            "method": "empirical_residual_quantiles",
            "outer_quantiles": outer_q,
            "inner_quantiles": inner_q,
            "outer_offsets_log10": [round(outer_lo, 6), round(outer_hi, 6)],
            "inner_offsets_log10": [round(inner_lo, 6), round(inner_hi, 6)],
            "in_sample_coverage": {
                "outer": round(forecast.coverage(residuals, outer_lo, outer_hi), 4),
                "inner": round(forecast.coverage(residuals, inner_lo, inner_hi), 4),
            },
            "note": "floor/ceiling (Idle/Redline) are the trend shifted by the 2.5th/97.5th percentiles of past fit residuals in log10 space, and the inner band by the 16th/84th -- empirical, skewed envelopes from history, not statistical confidence intervals (residuals are autocorrelated across multi-year cycles). Walk-forward calibration is published in data/backtest.json.",
        },
        "projections": projections,
        "trend_uncertainty": {
            "method": "circular_block_bootstrap",
            "block_days": bs["block_days"],
            "reps": bs["reps"],
            "seed": bs["seed"],
            "percentiles": bs["percentiles"],
            "b_low": round(float(np.percentile(boot[:, 1], p_lo)), 6),
            "b_high": round(float(np.percentile(boot[:, 1], p_hi)), 6),
            "fan": fan,
        },
        "scenario": scenario,
        "short_term": short_term,
        "realtime_z": realtime_z,
        "cycle_tops": cycle_tops,
        "cycle_top_era_maxima_sigma": era_maxima,
    }


# --------------------------------------------------------------------------
# 4-year cycle overlay (spec Section 8.2)
# --------------------------------------------------------------------------


def _fit_scenario(fit_rows: list[dict], genesis: date, start_str: str) -> dict | None:
    """Recent-window refit (default: since 2017) -- a counter-reading, not a
    replacement: if returns are diminishing, a fit over only recent cycles
    has a visibly flatter slope than the full-history one, and the site shows
    both rather than silently picking one."""
    start = _parse_date(start_str)
    rows = [r for r in fit_rows if _parse_date(r["date"]) >= start]
    if len(rows) < 365:
        return None
    x = np.log10([_days_since_genesis(_parse_date(r["date"]), genesis) for r in rows])
    y = np.log10([r["value"] for r in rows])
    a, b, sigma = forecast.ols_fit(x, y)
    return {
        "label": f"since-{start.year} fit",
        "fit_start_date": start.isoformat(),
        "a": round(a, 6),
        "b": round(b, 6),
        "sigma": round(sigma, 6),
        "n_points": len(rows),
    }


def _short_term_path(residuals: np.ndarray, last_date: date, last_d: int, a: float, b: float, cfg: dict) -> dict:
    """Trend + mean-reverting residual (AR(1) on residuals sampled every
    `sample_days`). Backtested to roughly halve 90-day error vs trend-only
    and add nothing beyond ~1 year, so it is only ever published as a
    <=1-year path. Bands are gaussian on the AR innovations (68%/95%)."""
    sample = cfg["sample_days"]
    phi, innov = forecast.ar1_residual(residuals, sample)
    r0 = float(residuals[-1])
    path = []
    for step, (mean, sd) in enumerate(forecast.ar1_path(r0, phi, innov, cfg["steps"]), start=1):
        day = last_d + step * sample
        trend = a + b * math.log10(day)
        center = trend + mean
        path.append(
            {
                "date": (last_date + timedelta(days=step * sample)).isoformat(),
                "day": day,
                "center": round(float(10**center), 2),
                "inner_low": round(float(10 ** (center - sd)), 2),
                "inner_high": round(float(10 ** (center + sd)), 2),
                "outer_low": round(float(10 ** (center - 1.96 * sd)), 2),
                "outer_high": round(float(10 ** (center + 1.96 * sd)), 2),
            }
        )
    half_life = forecast.half_life_days(phi, sample)
    return {
        "method": "trend_plus_ar1_residual",
        "sample_days": sample,
        "phi": round(phi, 6),
        "half_life_days": round(half_life, 1) if half_life is not None else None,
        "path": path,
    }


def _realtime_z_series(fit_rows: list[dict], genesis: date, start_str: str) -> list[dict]:
    """Point-in-time z-scores: on each month start, refit using ONLY data
    before that date and score that day's price. The site's other
    historical readings use today's fit (hindsight); this series is what a
    visitor could actually have seen at the time."""
    if not fit_rows:
        return []
    dates = [_parse_date(r["date"]) for r in fit_rows]
    days = np.array([_days_since_genesis(d, genesis) for d in dates], dtype=float)
    x = np.log10(days)
    y = np.log10([r["value"] for r in fit_rows])
    out = []
    by_date = {d: i for i, d in enumerate(dates)}
    for origin in forecast.month_starts(_parse_date(start_str), dates[-1]):
        n_before = bisect.bisect_left(dates, origin)
        if n_before < 365:
            continue
        a, b, sigma = forecast.ols_fit(x[:n_before], y[:n_before])
        i = by_date.get(origin)
        if i is None:
            continue
        resid = y[i] - (a + b * x[i])
        out.append({"date": origin.isoformat(), "z": round(float(resid / sigma), 4) if sigma else 0.0, "b": round(b, 4)})
    return out


def _nearest_price_on_or_after(price_series: list[dict], target: date) -> dict | None:
    for row in price_series:
        if _parse_date(row["date"]) >= target:
            return row
    return None


def compute_cycle_overlay(price_series: list[dict], constants: dict) -> dict:
    halving_dates = [_parse_date(d) for d in constants["cycle_overlay"]["halving_dates"]]
    by_date = {row["date"]: row["value"] for row in price_series}
    last_date = _parse_date(price_series[-1]["date"])

    avg_epoch_days = 4 * 365.25  # calendar approximation; fit_models.py has no live block height

    epochs = []
    for i, halving_date in enumerate(halving_dates):
        epoch_end = halving_dates[i + 1] if i + 1 < len(halving_dates) else None
        anchor_row = _nearest_price_on_or_after(price_series, halving_date)
        if anchor_row is None:
            continue
        anchor_price = anchor_row["value"]

        days_list, pct_list = [], []
        for row in price_series:
            d = _parse_date(row["date"])
            if d < halving_date:
                continue
            if epoch_end is not None and d >= epoch_end:
                break
            days_since = (d - halving_date).days
            pct = (row["value"] / anchor_price - 1.0) * 100.0
            days_list.append(days_since)
            pct_list.append(round(pct, 2))

        epochs.append(
            {
                "halving_date": halving_date.isoformat(),
                "epoch_end_date": epoch_end.isoformat() if epoch_end else None,
                "anchor_price": anchor_price,
                "is_current": epoch_end is None,
                "days_since_halving": days_list,
                "pct_performance": pct_list,
            }
        )

    current_epoch_meta = None
    if epochs and epochs[-1]["is_current"]:
        current = epochs[-1]
        days_into_epoch = (last_date - _parse_date(current["halving_date"])).days
        pct_complete = round(min(days_into_epoch / avg_epoch_days, 1.0) * 100.0, 1)
        current_pct_performance = current["pct_performance"][-1] if current["pct_performance"] else None

        # Percentile-rank the current epoch's performance against the prior
        # completed epochs' performance at the SAME days-since-halving offset
        # (nearest available). Only 3 historical epochs exist -- crude by
        # design, matching spec's "toy composite, methodology published
        # inline" framing for anything derived from this.
        comparison_values = []
        for epoch in epochs[:-1]:
            offsets = epoch["days_since_halving"]
            if not offsets:
                continue
            nearest_idx = min(range(len(offsets)), key=lambda i: abs(offsets[i] - days_into_epoch))
            comparison_values.append(epoch["pct_performance"][nearest_idx])

        cycle_percentile = None
        if comparison_values and current_pct_performance is not None:
            cycle_percentile = round(
                sum(1 for v in comparison_values if v <= current_pct_performance) / len(comparison_values) * 100.0,
                1,
            )

        current_epoch_meta = {
            "halving_date": current["halving_date"],
            "days_into_epoch": days_into_epoch,
            "pct_complete_of_avg_epoch": pct_complete,
            "pct_performance": current_pct_performance,
            "cycle_percentile_vs_prior_epochs": cycle_percentile,
        }

    next_est = constants["cycle_overlay"].get("next_halving_est_date")
    return {
        "epochs": epochs,
        "current_epoch": current_epoch_meta,
        # Chart annotation inputs (2026-10-01): the hero chart marks every
        # halving plus the next one's ESTIMATED month -- an estimate, labelled
        # as such, never a fixed appointment (block times vary).
        "halving_dates": [h.isoformat() for h in halving_dates],
        "next_halving_est_date": next_est,
    }


# --------------------------------------------------------------------------
# Mayer Multiple (spec Section 8.3)
# --------------------------------------------------------------------------


def compute_mayer_multiple(price_series: list[dict]) -> dict:
    values = [row["value"] for row in price_series]
    dates = [row["date"] for row in price_series]

    series = []
    for i in range(MAYER_WINDOW_DAYS - 1, len(values)):
        window = values[i - MAYER_WINDOW_DAYS + 1 : i + 1]
        sma = sum(window) / MAYER_WINDOW_DAYS
        multiple = values[i] / sma if sma else None
        if multiple is not None:
            series.append({"date": dates[i], "value": round(multiple, 4)})

    if not series:
        return {"current": None, "series": []}

    multiples = [row["value"] for row in series]
    current_multiple = multiples[-1]
    percentile = round(sum(1 for m in multiples if m <= current_multiple) / len(multiples) * 100.0, 1)

    return {
        "current": {
            "date": series[-1]["date"],
            "price": values[-1],
            "sma_200d": round(values[-1] / current_multiple, 2) if current_multiple else None,
            "multiple": current_multiple,
            "percentile": percentile,
        },
        "series": series,
    }


# --------------------------------------------------------------------------
# 200-Week Moving Average (spec Section 8.4)
# --------------------------------------------------------------------------


def _weekly_closes(price_series: list[dict]) -> list[dict]:
    """One row per ISO week: the last available daily close that week."""
    by_week: dict[tuple, dict] = {}
    for row in price_series:
        d = _parse_date(row["date"])
        iso_year, iso_week, _ = d.isocalendar()
        key = (iso_year, iso_week)
        by_week[key] = row  # later rows in the same week overwrite earlier ones
    return [by_week[k] for k in sorted(by_week)]


def compute_200wma(price_series: list[dict]) -> dict:
    weekly = _weekly_closes(price_series)
    values = [row["value"] for row in weekly]
    dates = [row["date"] for row in weekly]

    series = []
    for i in range(WMA_WINDOW_WEEKS - 1, len(values)):
        window = values[i - WMA_WINDOW_WEEKS + 1 : i + 1]
        wma = sum(window) / WMA_WINDOW_WEEKS
        distance_pct = (values[i] / wma - 1.0) * 100.0 if wma else None
        series.append({"date": dates[i], "price": values[i], "wma_200w": round(wma, 2), "distance_pct": round(distance_pct, 2)})

    if not series:
        return {"current": None, "series": []}

    return {"current": series[-1], "series": series}


# --------------------------------------------------------------------------
# Orchestration
# --------------------------------------------------------------------------


def run_fit(*, dry_run: bool = False) -> dict:
    price_doc = load_json(PRICE_HISTORY_PATH)
    # carried_forward rows are a repeat of the last real observation, written
    # under today's date during an outage (fetch_snapshot.py) -- real for
    # display (never blank a gauge), but not a genuine second data point.
    # Filtered once here, at the source, so every model derived from
    # price_series (power law, cycle overlay, Mayer, 200WMA) counts only
    # real observations instead of quietly inflating n_points with repeats.
    price_series = [row for row in price_doc["series"] if not row.get("carried_forward")]
    constants = load_json(MODEL_CONSTANTS_PATH)
    previous_models = load_json(MODELS_OUT_PATH) if MODELS_OUT_PATH.exists() else None

    power_law = fit_power_law(price_series, constants, previous_models)
    cycle_overlay = compute_cycle_overlay(price_series, constants)
    mayer_multiple = compute_mayer_multiple(price_series)
    wma_200 = compute_200wma(price_series)

    document = {
        "schema_version": 1,
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "power_law": power_law,
        "cycle_overlay": cycle_overlay,
        "mayer_multiple": mayer_multiple,
        "wma_200": wma_200,
    }

    # Schema-gate before writing (IMPROVEMENT_BACKLOG.md, 2026-07-25): a
    # malformed refit must fail the job loudly, not commit and silently
    # break the Price Models section.
    jsonschema.validate(document, load_json(SCHEMA_PATH))

    from pipeline.cycle_clock import build_cycle_clock, write_cycle_clock

    clock = build_cycle_clock(price_series, constants)
    if not dry_run:
        write_json(MODELS_OUT_PATH, document)
        write_cycle_clock(clock)

    return document


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    document = run_fit(dry_run=args.dry_run)
    pl = document["power_law"]["params"]
    print(f"power_law: a={pl['a']} b={pl['b']} r2={pl['r_squared']} sigma={pl['sigma']} n={pl['n_points']}")
    print(f"current deviation: {document['power_law']['current']['deviation_pct']}% (z={document['power_law']['current']['z_score']})")


if __name__ == "__main__":
    main()
