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

    def status(self) -> dict[str, object]:
        """Return the attributes of the status sensor."""
        return {
            "window_valid": self.valid,
            "window_import_kwh": round(self.import_kwh, 3) if self.valid else None,
            "window_allowed_w": round(self.cap) if self.cap is not None else None,
        }
