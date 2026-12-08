"""The 15 minute window, measured by the integration itself, free of Home Assistant.

With the switch "15-min-Fenster selbst rechnen" on, the integration sums the grid
import of each quarter hour (export counts 0) and turns evcc's limit into the
import the rest of the quarter may still draw, so the quarter's mean stays at
the limit: a short spike passes while the quarter has budget left, a spent
budget lowers it (to 0). evcc then writes the plain peak limit (its setting
"15-min-Messung: HA"); otherwise the window would count twice.

The same rules as the window of Omnibattery 2.0 (grid_view.py there):
quarters are counted on ``now`` (UTC; for time zones with whole or half-hour
offsets they coincide with the local ones). Within the first and the last
``WINDOW_GUARD_S`` of a quarter the result never exceeds the limit, the meter's
quarter may be a few seconds off. A quarter is trusted only when it began right
after a usable reading; a gap longer than ``WINDOW_GUARD_S``, an unusable
reading or a restart makes it untrusted until the next quarter, and the plain
limit applies.
"""

from __future__ import annotations

from datetime import datetime

from .const import QUARTER_S
from .regelung import quarter_start

WINDOW_GUARD_S = 30.0  # meter clock drift tolerated at a quarter boundary

# Values of the running quarter (``Window.values``), status attributes and sensors.
VALUE_KEYS = (
    "window_start",
    "window_remaining_s",
    "window_import_kwh",
    "window_limit_w",
    "window_budget_kwh",
    "window_open_kwh",
    "window_mean_w",
    "window_cap_w",
)


def window_cap(limit: float, start: datetime, sample_at: datetime, import_kwh: float) -> float:
    """Return the import allowed for the rest of the quarter, in W.

    Past the end of the quarter (a stale sample) the limit holds.
    """
    elapsed = (sample_at - start).total_seconds()
    remaining = QUARTER_S - elapsed
    if remaining <= 0:
        return limit
    allowed = max(0.0, (limit * QUARTER_S - import_kwh * 3.6e6) / remaining)
    if elapsed < WINDOW_GUARD_S or remaining < WINDOW_GUARD_S:
        allowed = min(allowed, limit)
    return allowed


class Window:
    """The import of the running quarter hour."""

    def __init__(self) -> None:
        """Start untrusted: what came before the start is unknown."""
        self.quarter: datetime | None = None
        self.import_kwh = 0.0
        self.valid = False
        self.cap: float | None = None
        self._sample_at: datetime | None = None
        self._last: float | None = None

    def gap(self) -> None:
        """Mark the quarter's sum incomplete after an unusable reading."""
        self.valid = False
        self._last = None

    def add(self, grid: float, now: datetime) -> None:
        """Add the interval since the last usable reading.

        The last reading is held over the interval (a meter reports a value
        until it changes). An interval crossing a quarter boundary counts
        whole for the new quarter (one sample of error, within the guard).
        """
        interval: float | None = None
        if self._sample_at is not None and self._last is not None:
            interval = (now - self._sample_at).total_seconds()
            if interval < 0 or interval > WINDOW_GUARD_S:
                interval = None
        imported = 0.0
        if interval is not None and self._last is not None:
            imported = max(0.0, self._last) * interval / 3.6e6
        quarter = quarter_start(now)
        if quarter != self.quarter:
            self.valid = self.quarter is not None and interval is not None
            self.quarter = quarter
            self.import_kwh = 0.0
        elif interval is None:
            self.valid = False
        self.import_kwh += imported
        self._sample_at = now
        self._last = grid

    def limit(self, limit: float, now: datetime) -> float:
        """Return the limit turned into the import the quarter may still draw.

        The plain limit while the quarter is not trusted or the last reading
        is from an earlier quarter.
        """
        self.cap = None
        if (
            not self.valid
            or self.quarter is None
            or self._sample_at is None
            or limit <= 0
            or (now - self.quarter).total_seconds() >= QUARTER_S
        ):
            return limit
        self.cap = window_cap(limit, self.quarter, self._sample_at, self.import_kwh)
        return self.cap

    def values(self, limit: float, now: datetime) -> dict[str, object]:
        """Return the state of the running quarter, for logging and comparison.

        Shown whether the switch is on or off, so the window can be watched
        before it controls anything. ``window_cap_w`` is what the window allows
        now (applied only with the switch on, see ``window_allowed_w``). All
        values are None while the quarter is not trusted; the budget values
        also without a limit.
        """
        trusted = (
            self.valid
            and self.quarter is not None
            and self._sample_at is not None
            and (now - self.quarter).total_seconds() < QUARTER_S
        )
        if not trusted or self.quarter is None or self._sample_at is None:
            return dict.fromkeys(VALUE_KEYS)
        elapsed = (self._sample_at - self.quarter).total_seconds()
        remaining = max(0.0, QUARTER_S - (now - self.quarter).total_seconds())
        mean = self.import_kwh * 3.6e6 / elapsed if elapsed > 0 else None
        values: dict[str, object] = dict.fromkeys(VALUE_KEYS)
        values.update(
            window_start=self.quarter,
            window_remaining_s=round(remaining),
            window_import_kwh=round(self.import_kwh, 3),
            window_mean_w=round(mean) if mean is not None else None,
        )
        if limit > 0:
            budget = limit * QUARTER_S / 3.6e6
            values.update(
                window_limit_w=round(limit),
                window_budget_kwh=round(budget, 3),
                window_open_kwh=round(max(0.0, budget - self.import_kwh), 3),
                window_cap_w=round(
                    window_cap(limit, self.quarter, self._sample_at, self.import_kwh)
                ),
            )
        return values

    def status(self, limit: float, now: datetime) -> dict[str, object]:
        """Return the attributes of the status sensor."""
        return {
            "window_valid": self.valid,
            "window_allowed_w": round(self.cap) if self.cap is not None else None,
            **self.values(limit, now),
        }
