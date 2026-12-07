"""Tests of the 15 minute window measured by the integration, without Home Assistant."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest

from custom_components.evcc_peak_fronius.fenster import WINDOW_GUARD_S, Window, window_cap
from custom_components.evcc_peak_fronius.regelung import Inputs, decide

Q = datetime(2026, 10, 25, 12, 0, tzinfo=UTC)  # start of a quarter


def feed(window: Window, start: datetime, seconds: int, grid: float, step: int = 5) -> datetime:
    """Feed one reading every ``step`` seconds; return the time of the last."""
    now = start
    for s in range(0, seconds + 1, step):
        now = start + timedelta(seconds=s)
        window.add(grid, now)
    return now


def test_window_cap_budget() -> None:
    # 2000 W for 900 s; 0.25 kWh drawn in the first 300 s: 1.8 MJ - 0.9 MJ over 600 s
    assert window_cap(2000, Q, Q + timedelta(seconds=300), 0.25) == pytest.approx(1500)
    # nothing drawn yet after 450 s: twice the limit over the second half
    assert window_cap(2000, Q, Q + timedelta(seconds=450), 0) == pytest.approx(4000)
    # budget spent: 0, never negative
    assert window_cap(2000, Q, Q + timedelta(seconds=600), 1.0) == 0


def test_window_cap_guard_bands() -> None:
    # within the first and the last 30 s never above the limit
    assert window_cap(2000, Q, Q + timedelta(seconds=10), 0) == 2000
    assert window_cap(2000, Q, Q + timedelta(seconds=880), 0) == 2000
    # but lower, if the budget is spent
    assert window_cap(2000, Q, Q + timedelta(seconds=880), 0.5) == 0
    # past the end the limit holds
    assert window_cap(2000, Q, Q + timedelta(seconds=900), 0.5) == 2000


def test_first_quarter_after_start_is_untrusted() -> None:
    w = Window()
    now = feed(w, Q + timedelta(minutes=5), 300, 1000)
    assert not w.valid
    assert w.limit(2000, now) == 2000
    assert w.cap is None


def test_quarter_trusted_after_continuous_readings() -> None:
    w = Window()
    feed(w, Q - timedelta(seconds=60), 55, 1000)  # last quarter, untrusted
    now = feed(w, Q, 300, 1000)  # this quarter, from its first second
    assert w.valid
    # 1000 W over 300 s (the interval crossing the boundary counts here as well)
    assert w.import_kwh == pytest.approx(1000 * 305 / 3.6e6)
    cap = w.limit(2000, now)
    assert cap == pytest.approx((2000 * 900 - 1000 * 305) / 600)
    assert w.cap == cap
    assert w.status() == {
        "window_valid": True,
        "window_import_kwh": round(1000 * 305 / 3.6e6, 3),
        "window_allowed_w": round(cap),
    }


def test_export_counts_zero() -> None:
    w = Window()
    feed(w, Q - timedelta(seconds=10), 5, -3000)
    now = feed(w, Q, 300, -3000)
    assert w.valid
    assert w.import_kwh == 0
    assert w.limit(2000, now) == pytest.approx(2000 * 900 / 600)


def test_gap_untrusted_until_next_quarter() -> None:
    w = Window()
    feed(w, Q - timedelta(seconds=10), 5, 1000)
    now = feed(w, Q, 120, 1000)
    assert w.valid

    # a reading more than 30 s after the last one: the sum is incomplete
    now += timedelta(seconds=WINDOW_GUARD_S + 1)
    w.add(1000, now)
    assert not w.valid
    assert w.limit(2000, now) == 2000

    # back with the next quarter, if the readings went on
    now = feed(w, now, int((Q + timedelta(minutes=15) - now).total_seconds()) + 60, 1000)
    assert w.valid


def test_outage_untrusted_until_next_quarter() -> None:
    w = Window()
    feed(w, Q - timedelta(seconds=10), 5, 1000)
    now = feed(w, Q, 120, 1000)
    w.gap()
    assert not w.valid
    now = feed(w, now + timedelta(seconds=5), 60, 1000)
    assert not w.valid, "the readings are back, the quarter stays incomplete"
    assert w.limit(2000, now) == 2000


def test_stale_reading_of_an_earlier_quarter_takes_the_limit() -> None:
    w = Window()
    feed(w, Q - timedelta(seconds=10), 5, 1000)
    now = feed(w, Q, 600, 1000)
    assert w.limit(2000, now + timedelta(minutes=6)) == 2000


def test_decide_shaves_against_the_window() -> None:
    now = Q + timedelta(minutes=5)
    base = {
        "now": now,
        "enabled": True,
        "limit": 2000.0,
        "limit_written_at": now - timedelta(minutes=1),
        "soc": 15.0,
        "threshold": 20.0,
        "request": "normal",
        "grid_charge_power": 0.0,
        "grid": 3000.0,
        "grid_updated": now,
        "battery": 500.0,
    }
    # evcc's limit: 3000 + 500 - 2000
    assert decide(Inputs(**base), owned=False, below=False).discharge == 1500  # type: ignore[arg-type]
    # the window allows 2600: 3000 + 500 - 2600
    windowed = Inputs(**base, shave_limit=2600.0)  # type: ignore[arg-type]
    assert decide(windowed, owned=False, below=False).discharge == 900
    # a spent window: everything above 0
    spent = Inputs(**base, shave_limit=0.0)  # type: ignore[arg-type]
    assert decide(spent, owned=False, below=False).discharge == 3500
