"""Cycle clock. Derived only from daily closes and the pinned ZigZag rules.

No price target, no holdings, no ladder. A trough is designated only after
the existing 70% top rule has fired and the lowest close since that high
has gone `trough_hold_sessions` with no lower close. Until then the next
top window is not computable. The halving-to-peak span is a second clock
and is never averaged with the first.

Run from the repo root: `python -m pipeline.cycle_clock`.
"""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import jsonschema

REPO_ROOT = Path(__file__).resolve().parent.parent
PRICE_HISTORY_PATH = REPO_ROOT / "data" / "history" / "price_daily.json"
CONSTANTS_PATH = REPO_ROOT / "pipeline" / "model_constants.json"
OUT_PATH = REPO_ROOT / "data" / "cycle_clock.json"
SCHEMA_PATH = REPO_ROOT / "pipeline" / "schemas" / "cycle_clock.schema.json"

FORBIDDEN = (
    "holdings",
    "wallet",
    "balance",
    "email",
    "gmail",
    "btc_stack",
    "icansquat",
    "trezor",
    "ladder",
    "price_target",
)

def _count_word(n: int) -> str:
    return {0: "no", 1: "one", 2: "two", 3: "three", 4: "four", 5: "five"}.get(n, str(n))


MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]

CLOCK_DEFAULTS = {
    "completed_pairs": 3,
    "trough_hold_sessions": 60,
    "trough_hold_sensitivity_sessions": [30, 90],
    "bear_sample_days": 7,
}


def _parse_date(value: str) -> date:
    return date.fromisoformat(value)


def _fmt_date(d: date) -> str:
    return f"{d.day} {MONTHS[d.month - 1]} {d.year}"


def _fmt_usd(price: float) -> str:
    if price >= 1000:
        return "$" + f"{round(price):,}"
    if price >= 100:
        return f"${price:.0f}"
    return f"${price:.2f}"


def _fmt_pct(pct: float) -> str:
    return f"{round(pct):.0f}%"


def pin_date(raw: str | None) -> date | None:
    """YYYY-MM pins land on the 15th, matching the power-law reading."""
    if not raw:
        return None
    if len(raw) == 7:
        year, month = raw.split("-")
        return date(int(year), int(month), 15)
    return _parse_date(raw)


def clock_constants(constants: dict) -> dict:
    merged = dict(CLOCK_DEFAULTS)
    merged.update(constants.get("cycle_clock") or {})
    return merged


def real_rows(price_series: list[dict]) -> list[dict]:
    rows = [row for row in price_series if not row.get("carried_forward") and row.get("value", 0) > 0]
    return sorted(rows, key=lambda row: row["date"])


def swing_events(price_series: list[dict], drawdown_pct: float, recovery_pct: float) -> list[dict]:
    """Same ZigZag as identify_cycle_tops, but it also records confirmed lows.

    The trailing extreme is always included and marked confirmed False.
    """
    if not price_series:
        return []
    events: list[dict] = []
    seeking_top = True
    extreme = price_series[0]
    for row in price_series[1:]:
        if seeking_top:
            if row["value"] >= extreme["value"]:
                extreme = row
            elif 1.0 - row["value"] / extreme["value"] >= drawdown_pct:
                events.append({"kind": "top", "date": extreme["date"], "price": extreme["value"], "confirmed": True})
                seeking_top = False
                extreme = row
        else:
            if row["value"] <= extreme["value"]:
                extreme = row
            elif row["value"] / extreme["value"] - 1.0 >= recovery_pct:
                events.append({"kind": "low", "date": extreme["date"], "price": extreme["value"], "confirmed": True})
                seeking_top = True
                extreme = row
    events.append(
        {
            "kind": "top" if seeking_top else "low",
            "date": extreme["date"],
            "price": extreme["value"],
            "confirmed": False,
        }
    )
    return events


def _pairs_peak_to_low(events: list[dict]) -> list[dict]:
    """Confirmed top followed by a confirmed low. The open extreme is excluded."""
    out = []
    for i, event in enumerate(events[:-1]):
        nxt = events[i + 1]
        if event["kind"] == "top" and event["confirmed"] and nxt["kind"] == "low" and nxt["confirmed"]:
            peak = _parse_date(event["date"])
            low = _parse_date(nxt["date"])
            out.append(
                {
                    "peak_date": event["date"],
                    "peak_price": event["price"],
                    "low_date": nxt["date"],
                    "low_price": nxt["price"],
                    "days": (low - peak).days,
                    "drawdown_pct": round((1.0 - nxt["price"] / event["price"]) * 100.0, 2),
                }
            )
    return out


def _pairs_low_to_high(events: list[dict]) -> list[dict]:
    """Confirmed low followed by the next top, confirmed or still open."""
    out = []
    for i, event in enumerate(events[:-1]):
        nxt = events[i + 1]
        if event["kind"] == "low" and event["confirmed"] and nxt["kind"] == "top":
            low = _parse_date(event["date"])
            high = _parse_date(nxt["date"])
            out.append(
                {
                    "low_date": event["date"],
                    "low_price": event["price"],
                    "high_date": nxt["date"],
                    "high_price": nxt["price"],
                    "days": (high - low).days,
                    "multiple": round(nxt["price"] / event["price"], 2),
                    "high_confirmed": bool(nxt["confirmed"]),
                }
            )
    return out


def _epoch_highs(events: list[dict], halving_dates: list[date]) -> list[dict]:
    """Days from each halving to that epoch's cycle high.

    Closed epochs use the highest *confirmed* ZigZag top inside the epoch.
    The open epoch uses its highest top, confirmed or not. This is not the
    highest close in the epoch: the 2020 epoch's highest close was the
    pre-2024-halving print, which is a different fact from the 2021 peak.
    """
    out = []
    for i, halving in enumerate(halving_dates):
        end = halving_dates[i + 1] if i + 1 < len(halving_dates) else None
        in_epoch = []
        for event in events:
            if event["kind"] != "top":
                continue
            when = _parse_date(event["date"])
            if when < halving:
                continue
            if end is not None and when >= end:
                continue
            if end is not None and not event["confirmed"]:
                continue
            in_epoch.append(event)
        if not in_epoch:
            continue
        high = max(in_epoch, key=lambda event: event["price"])
        out.append(
            {
                "halving_date": halving.isoformat(),
                "high_date": high["date"],
                "high_price": high["price"],
                "days": (_parse_date(high["date"]) - halving).days,
                "high_confirmed": bool(high["confirmed"]),
            }
        )
    return out


def _last(items: list[dict], n: int) -> list[dict]:
    if n <= 0:
        return []
    return items[-n:]


def _window(samples: list[dict], key: str = "days") -> dict | None:
    if not samples:
        return None
    days = [sample[key] for sample in samples]
    return {"min_days": min(days), "max_days": max(days)}


def _rows_between(price_series: list[dict], start: date, end: date) -> list[dict]:
    return [row for row in price_series if start <= _parse_date(row["date"]) <= end]


def _sample_drawdown(rows: list[dict], peak_date: date, peak_price: float, step: int) -> list[list[float]]:
    points = []
    last = len(rows) - 1
    for i, row in enumerate(rows):
        if i % step != 0 and i != last:
            continue
        day = (_parse_date(row["date"]) - peak_date).days
        drawdown = round((row["value"] / peak_price - 1.0) * 100.0, 2)
        points.append([day, drawdown])
    return points


def _add_days(d: date, days: int) -> str:
    return (d + timedelta(days=days)).isoformat()


def _phase(top_confirmed: bool, days_since: int, window: dict | None, designated: bool, trough_open: bool) -> str:
    if top_confirmed and designated:
        return "trough_designated"
    if top_confirmed and trough_open:
        return "confirmed_trough_open"
    if window is None:
        return "insufficient_data"
    if days_since < window["min_days"]:
        return "unconfirmed_early"
    if days_since <= window["max_days"]:
        return "unconfirmed_in_window"
    return "unconfirmed_past_window"


def _sentence(facts: dict) -> str:
    high = facts["era_high"]
    confirmed = "is a confirmed top" if high["confirmed"] else "is not a confirmed top"
    rule = "The 70% rule has fired." if high["confirmed"] else "The 70% rule has not fired."
    spans = facts["peak_to_low"]["samples"]
    day_list = ", ".join(str(sample["days"]) for sample in spans[:-1])
    if spans:
        day_list = f"{day_list} and {spans[-1]['days']}" if len(spans) > 1 else str(spans[0]["days"])
    else:
        day_list = "an empty sample"
    drawdowns = [sample["drawdown_pct"] for sample in spans]
    if drawdowns:
        against = f"{round(min(drawdowns)):.0f}–{round(max(drawdowns)):.0f}%"
    else:
        against = "no completed sample"
    if facts["top_window"]["computable"]:
        nxt = f"{_fmt_date(_parse_date(facts['top_window']['start']))}–{_fmt_date(_parse_date(facts['top_window']['end']))}, counted from the designated trough, not a price"
    else:
        nxt = "not computable until a trough is designated"
    return (
        f"Era high {_fmt_date(_parse_date(high['date']))} ({_fmt_usd(high['price'])}) {confirmed}. {rule} "
        f"Day {facts['days_since_high']} since that high. "
        f"The last {_count_word(len(spans))} confirmed lows landed on days {day_list}. "
        f"Drawdown is {_fmt_pct(facts['drawdown_pct'])}, against {against} at those lows. "
        f"Next top: {nxt}."
    )


def _window_copy(facts: dict) -> str:
    trough = facts["trough_so_far"]
    sens = trough["sensitivity"]
    sens_bits = ", ".join(f"{days}: {'designated' if sens[str(days)] else 'not designated'}" for days in sorted(int(k) for k in sens))
    trough_bit = (
        f"Trough so far is {_fmt_date(_parse_date(trough['date']))} at {_fmt_usd(trough['price'])}, "
        f"{trough['sessions_after']} sessions after it. That is not a low."
    )
    if facts["top_window"]["computable"]:
        tw = facts["top_window"]
        trough_clock = (
            f"Trough designated on {_fmt_date(_parse_date(tw['trough_date']))}. "
            f"Adding the measured low-to-high span ({facts['low_to_peak']['min_days']}–{facts['low_to_peak']['max_days']} days) "
            f"gives {_fmt_date(_parse_date(tw['start']))}–{_fmt_date(_parse_date(tw['end']))}. Not a price."
        )
    else:
        trough_clock = (
            "The trough clock is not computable: no trough has been designated. "
            "Designation requires the 70% top rule and then "
            f"{facts['rules']['trough_hold_sessions']} sessions with no lower close. "
            f"Sensitivity — {sens_bits}. {trough_bit}"
        )
    halv = facts["halving_to_peak"]
    if halv["samples"]:
        days = ", ".join(str(sample["days"]) for sample in halv["samples"])
        halv_clock = (
            f"The halving clock is separate. The last {_count_word(len(halv['samples']))} epoch highs printed {days} days after their halvings. "
            f"Added to the pinned estimate {halv['next_halving_est_date']}, that span is "
            f"{halv['window_start']}–{halv['window_end']}. It is not averaged with the trough clock."
        )
    else:
        halv_clock = "The halving clock has no measured epoch high yet."
    if facts["clocks_disagree"] is True:
        halv_clock += " The two windows do not overlap."
    elif facts["clocks_disagree"] is False:
        halv_clock += " The two windows overlap. They are still shown separately."
    else:
        halv_clock += " There is nothing to average, because the trough window does not exist yet."
    return trough_clock + " " + halv_clock


def _amplitude_note(facts: dict) -> str:
    samples = facts["low_to_peak"]["samples"]
    if len(samples) < 2:
        return "Not enough completed low-to-high spans to describe a step. Not a forecast."
    multiples = ", ".join(f"{sample['multiple']:.2f}×" for sample in samples)
    illustration = facts["stepped_multiple_illustration"]
    return (
        f"Low-to-next-high multiples on the last {_count_word(len(samples))} measured spans: {multiples}. "
        f"The last step was {illustration['last_step_ratio']:.2f} of the one before it. "
        f"Applying that step once more is {illustration['multiple']:.2f}×. "
        f"n={illustration['n']}. Not a forecast. No dollar price is attached, because a multiple is not a target."
    )


def build_cycle_clock(price_series: list[dict], constants: dict, *, generated_at: str | None = None) -> dict:
    cfg = clock_constants(constants)
    pl = constants.get("power_law") or {}
    drawdown_pct = float(pl.get("cycle_top_drawdown_confirm_pct", 0.70))
    recovery_pct = float(pl.get("cycle_top_recovery_confirm_pct", 0.50))
    n_pairs = int(cfg["completed_pairs"])
    hold = int(cfg["trough_hold_sessions"])
    sensitivity = sorted({int(hold), *[int(x) for x in cfg["trough_hold_sensitivity_sessions"]]})
    step = int(cfg["bear_sample_days"])
    rows = real_rows(price_series)
    if len(rows) < 2:
        raise ValueError("cycle clock needs at least two daily closes")

    events = swing_events(rows, drawdown_pct, recovery_pct)
    peak_to_low = _last(_pairs_peak_to_low(events), n_pairs)
    low_to_high = _last(_pairs_low_to_high(events), n_pairs)
    halving_dates = [_parse_date(d) for d in (constants.get("cycle_overlay") or {}).get("halving_dates") or []]
    epoch_highs = _last(_epoch_highs(events, halving_dates), n_pairs)
    ptl_window = _window(peak_to_low)
    lth_window = _window(low_to_high)
    htp_window = _window(epoch_highs)

    trailing = events[-1]
    # The open high is the trailing unconfirmed top, or the last confirmed top
    # when the walk is still tracking a low after that top.
    if trailing["kind"] == "top":
        era = trailing
        tracking_low = False
    else:
        tops = [event for event in events if event["kind"] == "top"]
        era = tops[-1]
        tracking_low = True
    era_date = _parse_date(era["date"])
    last = rows[-1]
    last_date = _parse_date(last["date"])
    days_since = (last_date - era_date).days
    drawdown_now = (1.0 - last["value"] / era["price"]) * 100.0
    since_high = _rows_between(rows, era_date, last_date)
    trough_row = min(since_high, key=lambda row: (row["value"], row["date"]))
    # First day the minimum printed, not a later tie.
    trough_price = trough_row["value"]
    trough_date = _parse_date(next(row["date"] for row in since_high if row["value"] == trough_price))
    sessions_after = sum(1 for row in since_high if _parse_date(row["date"]) > trough_date)
    max_dd = (1.0 - trough_price / era["price"]) * 100.0
    top_confirmed = bool(era["confirmed"]) or max_dd + 1e-9 >= drawdown_pct * 100.0
    # ZigZag marks the top confirmed when the threshold first prints. Trust that
    # flag when the extreme itself was closed; also treat a later print of the
    # same threshold as confirmation if the trailing object is still the high.
    if tracking_low:
        top_confirmed = True
    elif era["confirmed"]:
        top_confirmed = True
    else:
        top_confirmed = max_dd + 1e-9 >= drawdown_pct * 100.0

    sens = {}
    for sessions in sensitivity:
        sens[str(sessions)] = bool(top_confirmed and sessions_after >= sessions)
    designated = bool(sens.get(str(hold), False))
    trough_open = bool(top_confirmed and not designated)

    phase = _phase(top_confirmed, days_since, ptl_window, designated, trough_open)

    top_window: dict = {"computable": False}
    if designated and lth_window is not None:
        top_window = {
            "computable": True,
            "trough_date": trough_date.isoformat(),
            "start": _add_days(trough_date, lth_window["min_days"]),
            "end": _add_days(trough_date, lth_window["max_days"]),
        }

    next_pin = pin_date((constants.get("cycle_overlay") or {}).get("next_halving_est_date"))
    if next_pin and htp_window is not None:
        halv_start = _add_days(next_pin, htp_window["min_days"])
        halv_end = _add_days(next_pin, htp_window["max_days"])
    else:
        halv_start = halv_end = None

    clocks_disagree = None
    if top_window["computable"] and halv_start and halv_end:
        clocks_disagree = top_window["end"] < halv_start or halv_end < top_window["start"]

    bears = []
    for sample in peak_to_low:
        path_rows = _rows_between(rows, _parse_date(sample["peak_date"]), _parse_date(sample["low_date"]))
        bears.append(
            {
                "label": sample["peak_date"][:4],
                "peak_date": sample["peak_date"],
                "is_current": False,
                "points": _sample_drawdown(path_rows, _parse_date(sample["peak_date"]), sample["peak_price"], step),
            }
        )
    bears.append(
        {
            "label": str(era_date.year),
            "peak_date": era_date.isoformat(),
            "is_current": True,
            "points": _sample_drawdown(since_high, era_date, era["price"], step),
        }
    )

    multiples = [sample["multiple"] for sample in low_to_high]
    if len(multiples) >= 2 and multiples[-2] > 0:
        ratio = multiples[-1] / multiples[-2]
        illustration = {
            "n": len(multiples),
            "last_step_ratio": round(ratio, 4),
            "multiple": round(multiples[-1] * ratio, 2),
            "is_forecast": False,
        }
    else:
        illustration = {"n": len(multiples), "last_step_ratio": None, "multiple": None, "is_forecast": False}

    facts = {
        "schema_version": 1,
        "generated_at": generated_at or datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "as_of": last_date.isoformat(),
        "phase": phase,
        "era_high": {
            "date": era_date.isoformat(),
            "price": era["price"],
            "confirmed": top_confirmed,
        },
        "days_since_high": days_since,
        "drawdown_pct": round(drawdown_now, 2),
        "max_drawdown_pct": round(max_dd, 2),
        "figures": [
            {"label": "Day since the high", "value": str(days_since)},
            {"label": "Drawdown from the high", "value": _fmt_pct(drawdown_now)},
            {
                "label": "Next top window",
                "value": "Not computable" if not top_window["computable"] else f"{top_window['start']}–{top_window['end']}",
            },
        ],
        "peak_to_low": {
            "min_days": None if ptl_window is None else ptl_window["min_days"],
            "max_days": None if ptl_window is None else ptl_window["max_days"],
            "samples": peak_to_low,
        },
        "low_to_peak": {
            "min_days": None if lth_window is None else lth_window["min_days"],
            "max_days": None if lth_window is None else lth_window["max_days"],
            "samples": low_to_high,
        },
        "halving_to_peak": {
            "min_days": None if htp_window is None else htp_window["min_days"],
            "max_days": None if htp_window is None else htp_window["max_days"],
            "samples": epoch_highs,
            "next_halving_est_date": next_pin.isoformat() if next_pin else None,
            "window_start": halv_start,
            "window_end": halv_end,
        },
        "top_window": top_window,
        "clocks_disagree": clocks_disagree,
        "trough_so_far": {
            "date": trough_date.isoformat(),
            "price": trough_price,
            "sessions_after": sessions_after,
            "designated": designated,
            "sensitivity": sens,
        },
        "stepped_multiple_illustration": illustration,
        "bears": bears,
        "rules": {
            "drawdown_confirm_pct": drawdown_pct,
            "recovery_confirm_pct": recovery_pct,
            "trough_hold_sessions": hold,
            "trough_hold_sensitivity_sessions": sensitivity,
            "completed_pairs": n_pairs,
            "bear_sample_days": step,
            "note": (
                "Peak-to-low and low-to-high spans are the last completed_pairs ZigZag pairs "
                "from daily closes, using the same 70/50 thresholds as cycle tops. "
                "A trough is designated only after that 70% rule has fired and the lowest close "
                "since the high has held for trough_hold_sessions. The halving window is not averaged in. "
                "The stepped multiple is n of those pairs and is not a forecast."
            ),
        },
    }
    facts["sentence"] = _sentence(facts)
    facts["window_copy"] = _window_copy(facts)
    facts["amplitude_note"] = _amplitude_note(facts)
    return facts


def assert_public(document: dict) -> None:
    blob = json.dumps(document).lower()
    for needle in FORBIDDEN:
        if needle in blob:
            raise ValueError(f"cycle clock contains forbidden token {needle!r}")
    if document["stepped_multiple_illustration"].get("is_forecast"):
        raise ValueError("stepped multiple must not be marked as a forecast")
    if "bottom" in document["sentence"].lower():
        raise ValueError("cycle clock sentence must not call a trough a bottom")


def write_cycle_clock(document: dict, path: Path | None = None) -> Path:
    path = path or OUT_PATH
    assert_public(document)
    schema = json.loads(SCHEMA_PATH.read_text())
    jsonschema.validate(document, schema)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w") as handle:
        json.dump(document, handle, indent=2, allow_nan=False)
        handle.write("\n")
    return path


def main() -> None:
    price_doc = json.loads(PRICE_HISTORY_PATH.read_text())
    constants = json.loads(CONSTANTS_PATH.read_text())
    document = build_cycle_clock(price_doc["series"], constants)
    write_cycle_clock(document)
    print(f"phase={document['phase']} as_of={document['as_of']} days={document['days_since_high']}")


if __name__ == "__main__":
    main()
