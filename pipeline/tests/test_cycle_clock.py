"""The cycle clock must reproduce the measured spans from committed closes.

364, 378 and 406 are the last three confirmed peak-to-low counts.
1050, 1059 and 1067 are the last three low-to-next-high counts.
The October 2025 high is not a confirmed top, so the next window is blank.
"""

import json
from datetime import date, timedelta
from pathlib import Path

import jsonschema
import pytest

from pipeline import cycle_clock

REPO_ROOT = Path(__file__).resolve().parents[2]


def _history_and_constants():
    price = json.loads((REPO_ROOT / "data" / "history" / "price_daily.json").read_text())
    constants = json.loads((REPO_ROOT / "pipeline" / "model_constants.json").read_text())
    return price["series"], constants


def _built():
    series, constants = _history_and_constants()
    return cycle_clock.build_cycle_clock(series, constants, generated_at="2026-12-06T00:00:00Z")


def test_last_three_peak_to_low_days_are_the_measured_bears():
    doc = _built()
    assert sorted(sample["days"] for sample in doc["peak_to_low"]["samples"]) == [364, 378, 406]
    assert doc["peak_to_low"]["min_days"] == 364
    assert doc["peak_to_low"]["max_days"] == 406


def test_last_three_low_to_high_days_include_the_open_high():
    doc = _built()
    assert sorted(sample["days"] for sample in doc["low_to_peak"]["samples"]) == [1050, 1059, 1067]
    assert doc["low_to_peak"]["min_days"] == 1050
    assert doc["low_to_peak"]["max_days"] == 1067
    assert doc["low_to_peak"]["samples"][-1]["high_confirmed"] is False


def test_halving_to_epoch_high_days():
    doc = _built()
    assert sorted(sample["days"] for sample in doc["halving_to_peak"]["samples"]) == [526, 535, 547]


def test_open_high_is_not_a_confirmed_top_and_window_is_blank():
    doc = _built()
    assert doc["as_of"] == "2026-12-05"
    assert doc["era_high"]["date"] == "2025-10-07"
    assert doc["era_high"]["confirmed"] is False
    assert doc["days_since_high"] == 424
    assert doc["phase"] == "unconfirmed_past_window"
    assert doc["top_window"] == {"computable": False}
    assert doc["clocks_disagree"] is None
    assert doc["trough_so_far"]["designated"] is False
    assert "not computable" in doc["sentence"]
    assert "bottom" not in doc["sentence"].lower()


def test_stepped_multiple_is_not_a_dollar_forecast():
    doc = _built()
    illustration = doc["stepped_multiple_illustration"]
    assert illustration["is_forecast"] is False
    assert illustration["n"] == 3
    assert illustration["multiple"] < 10
    blob = json.dumps(doc)
    assert "price_target" not in blob
    for needle in cycle_clock.FORBIDDEN:
        assert needle not in blob.lower()


def test_committed_file_matches_a_fresh_build():
    fresh = _built()
    committed = json.loads((REPO_ROOT / "data" / "cycle_clock.json").read_text())
    fresh["generated_at"] = committed["generated_at"]
    assert fresh == committed
    schema = json.loads((REPO_ROOT / "pipeline" / "schemas" / "cycle_clock.schema.json").read_text())
    jsonschema.validate(committed, schema)


def test_public_page_does_not_prefill_a_ladder():
    html = (REPO_ROOT / "index.html").read_text()
    for token in ("150000", "175000", "10.26", "trezor"):
        assert token not in html.lower()


def test_sensitivity_and_designation_on_a_synthetic_bear():
    rows = []
    day = date(2018, 1, 1)

    def extend(n, value):
        nonlocal day
        for _ in range(n):
            rows.append({"date": day.isoformat(), "value": float(value)})
            day += timedelta(days=1)

    for i in range(20):
        extend(1, 50 + i * 5)  # climbs to 145
    extend(5, 40)  # 72% under 145, confirms the top
    extend(10, 30)  # lower low
    extend(10, 80)  # more than 50% off 30, confirms the low
    extend(10, 200)  # new high
    extend(5, 50)  # 75% under 200, confirms that top
    extend(100, 40)  # hold the trough past 60 and 90 sessions

    constants = {
        "power_law": {"cycle_top_drawdown_confirm_pct": 0.70, "cycle_top_recovery_confirm_pct": 0.50},
        "cycle_overlay": {"halving_dates": [], "next_halving_est_date": None},
        "cycle_clock": {
            "completed_pairs": 3,
            "trough_hold_sessions": 60,
            "trough_hold_sensitivity_sessions": [30, 90],
            "bear_sample_days": 7,
        },
    }
    doc = cycle_clock.build_cycle_clock(rows, constants, generated_at="2026-01-01T00:00:00Z")
    assert doc["era_high"]["confirmed"] is True
    assert doc["era_high"]["price"] == 200
    assert doc["phase"] == "trough_designated"
    assert doc["trough_so_far"]["sensitivity"]["30"] is True
    assert doc["trough_so_far"]["sensitivity"]["60"] is True
    assert doc["trough_so_far"]["sensitivity"]["90"] is True
    assert doc["top_window"]["computable"] is True
    assert "bottom" not in doc["sentence"].lower()


def test_forbidden_token_refuses_to_write(tmp_path):
    doc = _built()
    doc["sentence"] = doc["sentence"] + " trezor"
    with pytest.raises(ValueError, match="forbidden"):
        cycle_clock.write_cycle_clock(doc, tmp_path / "cycle_clock.json")
