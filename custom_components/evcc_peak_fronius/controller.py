"""The controller: gathers the inputs, applies the rules, writes the battery.

It only talks to Home Assistant entities (the select and numbers of
fronius_modbus); it never opens a Modbus connection of its own, as the
inverter takes one client only.
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
import math
from collections.abc import Callable
from datetime import date, datetime, timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    ATTR_ENTITY_ID,
    EVENT_HOMEASSISTANT_STOP,
    STATE_UNAVAILABLE,
    STATE_UNKNOWN,
)
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, State, callback
from homeassistant.helpers import issue_registry as ir
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_BATTERY_CHARGE_POWER,
    CONF_BATTERY_INVERT,
    CONF_BATTERY_POWER,
    CONF_DISCHARGE_LIMIT,
    CONF_GRID_CHARGE,
    CONF_GRID_INVERT,
    CONF_GRID_POWER,
    CONF_MODE,
    CONF_RESET_BUTTON,
    CONF_SOC,
    CONFLICT_AFTER_WRITES,
    DOMAIN,
    EVAL_INTERVAL_S,
    LIMIT_LATE_S,
    METER_STALE_S,
    MIN_EVAL_GAP_S,
    MIN_WRITE_GAP_S,
    MODE_ATTEMPTS_BEFORE_RESET,
    MODE_AUTO,
    MODE_BLOCK_DISCHARGE,
    MODE_DISCHARGE_LIMIT,
    MODE_GRID_CHARGE,
    MODE_KEYS,
    MODE_NAMES,
    MODE_RETRY_S,
    MODE_STABLE_S,
    POWER_STEP_W,
    RAISE_RESERVE_W,
    RECONNECT_S,
    REQUEST_NORMAL,
    SETTLE_S,
    STORAGE_VERSION,
    WRITE_TOLERANCE_W,
)
from .fenster import Window
from .regelung import (
    DISCHARGE_MAX,
    STATUS_METER_OUTAGE,
    STATUS_NO_EVCC,
    Inputs,
    Target,
    decide,
    fit,
    quarter_start,
    should_write,
)

_LOGGER = logging.getLogger(__name__)

RELEASE_TIMEOUT_S = 8
MAX_RETRY_S = 300  # a failing write is tried again at most this far apart


def _float(state: State | None) -> float | None:
    """Return the numeric state, ``None`` if it has none."""
    if state is None or state.state in (STATE_UNAVAILABLE, STATE_UNKNOWN):
        return None
    try:
        value = float(state.state)
    except ValueError:
        return None
    # "nan" and "inf" parse as numbers, they are no measurement
    return value if math.isfinite(value) else None


def _mode_name(state: State) -> str:
    """Return the mode of the select by its name, whatever naming it uses."""
    return MODE_NAMES.get(state.state, state.state)


def _usable(state: State | None) -> bool:
    """Return whether an entity can be written.

    Home Assistant answers a call to an unavailable entity with success and
    does nothing.
    """
    return state is not None and state.state not in (STATE_UNAVAILABLE, STATE_UNKNOWN)


class PeakController:
    """Peak shaving for one Fronius inverter."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Read the configured entities and prepare the state."""
        self.hass = hass
        self.entry = entry
        conf = {**entry.data, **entry.options}
        self.grid_entity: str = conf[CONF_GRID_POWER]
        self.grid_invert: bool = conf.get(CONF_GRID_INVERT, False)
        self.battery_entity: str = conf[CONF_BATTERY_POWER]
        self.battery_invert: bool = conf.get(CONF_BATTERY_INVERT, False)
        self.battery_charge_entity: str | None = conf.get(CONF_BATTERY_CHARGE_POWER) or None
        self.soc_entity: str = conf[CONF_SOC]
        self.mode_entity: str = conf[CONF_MODE]
        self.discharge_entity: str = conf[CONF_DISCHARGE_LIMIT]
        self.grid_charge_entity: str = conf[CONF_GRID_CHARGE]
        self.reset_entity: str | None = conf.get(CONF_RESET_BUTTON) or None

        # Values set by evcc through the own entities.
        self.enabled = False
        self.limit = 0.0
        self.limit_written_at: datetime | None = None
        self.threshold = 20.0
        self.request = REQUEST_NORMAL
        self.grid_charge_power = 0.0
        # the 15 minute window measured by the integration (switch), see fenster.py
        self.window_enabled = False
        self.window = Window()

        # Control state.
        self.owned = False
        self.below = False
        self.status = STATUS_NO_EVCC
        self.discharge_target: float | None = None
        self.writes_today = 0
        self._writes_day: date | None = None
        self._last_write: datetime | None = None
        self._last_lowered: datetime | None = None
        self._mode_written: datetime | None = None
        self._mode_written_value: str | None = None
        self._reconnect_until: datetime | None = None  # measurements frozen until then
        self._mode_attempts = 0
        self._failing: dict[str, tuple[int, datetime]] = {}  # failures, last try
        # writes of the same mode without it staying, see _count_mode_write
        self._conflict_mode: str | None = None
        self._conflict_writes = 0
        self._conflict_written: datetime | None = None
        self._shown: tuple[str, datetime] | None = None  # mode shown as wanted, since
        self._force_write = False  # write the numbers once after an own mode change
        self._unsub_stop: CALLBACK_TYPE | None = None
        self._retry: CALLBACK_TYPE | None = None  # evaluation after the write gap
        self._late = False  # the limit shows 0, see limit_shown

        self._store: Store[dict[str, Any]] = Store(
            hass, STORAGE_VERSION, f"{DOMAIN}.{entry.entry_id}"
        )
        self._listeners: list[CALLBACK_TYPE] = []
        self._unsubs: list[CALLBACK_TYPE] = []
        self._task: asyncio.Task[None] | None = None
        self._pending = False
        self._last_eval: datetime | None = None
        self._stopped = False

    # ------------------------------------------------------------------
    # Lifecycle
    # ------------------------------------------------------------------

    async def async_load(self) -> None:
        """Load whether the integration held the mode before the restart."""
        data = await self._store.async_load() or {}
        self.owned = bool(data.get("owned", False))

    @callback
    def async_start(self) -> None:
        """Follow the inputs and evaluate periodically."""
        self._unsubs.append(
            async_track_state_change_event(
                self.hass,
                [
                    self.grid_entity,
                    self.battery_entity,
                    *([self.battery_charge_entity] if self.battery_charge_entity else []),
                    self.soc_entity,
                    self.mode_entity,
                    self.discharge_entity,
                    self.grid_charge_entity,
                ],
                self._on_input,
            )
        )
        self._unsubs.append(
            async_track_time_interval(self.hass, self._on_tick, timedelta(seconds=EVAL_INTERVAL_S))
        )
        self._unsub_stop = self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, self._on_stop)
        self.schedule()

    async def async_stop(self) -> None:
        """Stop controlling and hand the battery back."""
        self._stopped = True
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        if self._unsub_stop is not None:
            self._unsub_stop()
            self._unsub_stop = None
        if self._retry is not None:
            self._retry()
            self._retry = None
        if self._task is not None and not self._task.done():
            # a write in flight finishes before the hand back starts
            self._task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await self._task
        self._end_conflict()
        await self.async_release()

    async def async_release(self) -> None:
        """Set the mode back to Auto if the integration holds it (best effort)."""
        if not self.owned:
            return
        mode_state = self.hass.states.get(self.mode_entity)
        if not _usable(mode_state):
            _LOGGER.warning("Mode not handed back: %s not available", self.mode_entity)
            return
        # free the limit first: should Auto not land, the battery is free. Each
        # step on its own: Auto is tried also when freeing fails or hangs
        try:
            async with asyncio.timeout(RELEASE_TIMEOUT_S):
                await self._free_limits(_mode_name(mode_state))
        except Exception:
            _LOGGER.warning("Limit not freed before the hand back", exc_info=True)
        try:
            async with asyncio.timeout(RELEASE_TIMEOUT_S):
                await self._call_mode(MODE_AUTO)
        except Exception:
            _LOGGER.warning("Mode not handed back to Auto", exc_info=True)
            return
        await self._set_owned(False)

    async def _on_stop(self, _event: Event) -> None:
        """Home Assistant stops: nobody controls the battery any more."""
        self._unsub_stop = None  # a listener of async_listen_once is gone once called
        await self.async_stop()

    async def _free_limits(self, mode: str) -> None:
        """Set the limit of the running mode free: discharge maximum, grid charge 0."""
        if mode == MODE_DISCHARGE_LIMIT:
            state = self.hass.states.get(self.discharge_entity)
            if _usable(state):
                maximum = float(state.attributes.get("max", 100000))
                current = _float(state)
                if current is None or abs(maximum - current) >= POWER_STEP_W:
                    await self._call_number(self.discharge_entity, maximum)
        elif mode == MODE_GRID_CHARGE:
            state = self.hass.states.get(self.grid_charge_entity)
            if _usable(state) and _float(state) != 0:
                await self._call_number(self.grid_charge_entity, 0)

    # ------------------------------------------------------------------
    # Values from the own entities
    # ------------------------------------------------------------------

    @callback
    def async_add_listener(self, update: CALLBACK_TYPE) -> Callable[[], None]:
        """Register an entity that shows controller values."""
        self._listeners.append(update)
        return lambda: self._listeners.remove(update)

    @callback
    def _notify(self) -> None:
        for update in list(self._listeners):
            update()

    @callback
    def set_enabled(self, enabled: bool) -> None:
        """Peak shaving on or off (written by evcc)."""
        self.enabled = enabled
        self.schedule()

    @callback
    def set_limit(self, limit: float) -> None:
        """Take the allowed grid power of the window, also evcc's sign of life."""
        self.limit = limit
        # 0 means expired: written by hand it hands the battery back right away
        self.limit_written_at = dt_util.utcnow() if limit > 0 else None
        self._notify()
        self.schedule()

    def limit_shown(self) -> float:
        """Return the limit entity's state: the limit evcc wrote last.

        The sign of life is the time of the write, not the value. Only should evcc
        not have written by LIMIT_LATE_S into a quarter, the entity shows 0: an
        evcc that writes only a changed limit writes it again within the grace.
        """
        return 0.0 if self._limit_late(dt_util.utcnow()) else self.limit

    def _limit_late(self, now: datetime) -> bool:
        written = self.limit_written_at
        start = quarter_start(now)
        return (
            written is not None
            and written < start
            and now - start >= timedelta(seconds=LIMIT_LATE_S)
        )

    @callback
    def set_window_enabled(self, enabled: bool) -> None:
        """Measure the 15 minute window here (on) or take evcc's limit as is."""
        self.window_enabled = enabled
        self._notify()
        self.schedule()

    @callback
    def set_threshold(self, threshold: float) -> None:
        """Soc threshold of the reserve (written by evcc)."""
        self.threshold = threshold
        self.schedule()

    @callback
    def set_request(self, request: str) -> None:
        """Take the request normal, grid charging or hold (written by evcc)."""
        self.request = request
        self.schedule()

    @callback
    def set_grid_charge_power(self, power: float) -> None:
        """Grid charge power for the request grid charging (written by evcc)."""
        self.grid_charge_power = power
        self.schedule()

    # ------------------------------------------------------------------
    # Evaluation
    # ------------------------------------------------------------------

    @callback
    def _on_input(self, _event: Event) -> None:
        self.schedule()

    @callback
    def _on_tick(self, now: datetime) -> None:
        late = self._limit_late(dt_util.utcnow())
        if late != self._late:
            # the limit shows 0 or the written value again, see limit_shown
            self._late = late
            self._notify()
        self.schedule()

    @callback
    def schedule(self) -> None:
        """Evaluate soon; one evaluation at a time, at most one per second."""
        if self._stopped:
            return
        if self._task is not None and not self._task.done():
            self._pending = True
            return
        self._task = self.entry.async_create_background_task(
            self.hass, self._run(), f"{DOMAIN} evaluation"
        )

    async def _run(self) -> None:
        while True:
            # grid and battery power arrive one after the other: collect them
            wait = SETTLE_S
            if self._last_eval is not None:
                since = (dt_util.utcnow() - self._last_eval).total_seconds()
                wait = max(wait, MIN_EVAL_GAP_S - since)
            if wait > 0:
                await asyncio.sleep(wait)
            # changes up to here are part of this evaluation
            self._pending = False
            self._last_eval = dt_util.utcnow()
            try:
                await self.async_evaluate()
            except Exception:
                _LOGGER.exception("Evaluation failed")
            if not self._pending or self._stopped:
                return

    def _inputs(self, now: datetime) -> Inputs:
        grid_state = self.hass.states.get(self.grid_entity)
        grid = _float(grid_state)
        if grid is not None and self.grid_invert:
            grid = -grid
        battery = _float(self.hass.states.get(self.battery_entity))
        if battery is not None and self.battery_invert:
            battery = -battery
        if battery is not None and self.battery_charge_entity is not None:
            # two sensors, both positive: discharging minus charging
            charge = _float(self.hass.states.get(self.battery_charge_entity))
            battery = None if charge is None else battery - charge
        updated = None
        if grid is not None and grid_state is not None:
            updated = getattr(grid_state, "last_reported", None) or grid_state.last_updated
        if self._reconnect_until is not None and now < self._reconnect_until:
            # the values look fresh but repeat the last read: a meter outage
            updated = None
        # the window counts in every evaluation, so it is complete once switched on
        if grid is None or updated is None or now - updated > timedelta(seconds=METER_STALE_S):
            self.window.gap()
        else:
            self.window.add(grid, now)
        shave_limit = None
        if self.window_enabled:
            shave_limit = self.window.limit(self.limit, now)
        else:
            self.window.cap = None
        return Inputs(
            now=now,
            enabled=self.enabled,
            limit=self.limit,
            limit_written_at=self.limit_written_at,
            soc=_float(self.hass.states.get(self.soc_entity)),
            threshold=self.threshold,
            request=self.request,
            grid_charge_power=self.grid_charge_power,
            grid=grid,
            grid_updated=updated,
            battery=battery,
            shave_limit=shave_limit,
        )

    async def async_evaluate(self) -> None:
        """Apply the rules once and write what has to change."""
        now = dt_util.utcnow()
        target = decide(self._inputs(now), owned=self.owned, below=self.below)
        self.below = target.below
        if target.status != self.status:
            if target.status == STATUS_NO_EVCC:
                _LOGGER.warning("No limit from evcc in time: peak shaving stops")
            elif target.status == STATUS_METER_OUTAGE:
                _LOGGER.warning(
                    "Grid power %s missing or stale: %s",
                    self.grid_entity,
                    "held as it is" if target.keep else "discharge free",
                )
        self.status = target.status
        self.discharge_target = target.discharge
        try:
            await self._apply(target, now)
        finally:
            self._notify()

    async def _apply(self, target: Target, now: datetime) -> None:
        if target.keep:
            await self._keep_held(now)
            return
        if target.mode is None:
            self._end_conflict()
            await self._set_owned(target.owned)
            return
        mode_state = self.hass.states.get(self.mode_entity)
        if not _usable(mode_state):
            return
        current = _mode_name(mode_state)
        if current != target.mode:
            self._shown = None
            if target.mode == MODE_AUTO and await self._free_before_release(current, now):
                return
            await self._change_mode(target.mode, now)
            return
        if self._mode_written_value == target.mode:
            # fronius_modbus reset the limits with the mode change; the number
            # entities may still show the old value until its next scan
            self._force_write = True
        if self._shown is None or self._shown[0] != current:
            self._shown = (current, now)
        elif now - self._shown[1] >= timedelta(seconds=MODE_STABLE_S):
            self._end_conflict()
        self._mode_attempts = 0
        self._mode_written = None
        self._mode_written_value = None
        await self._set_owned(target.owned)
        force = self._force_write
        if target.discharge is not None:
            entity, value, raise_immediately = self.discharge_entity, target.discharge, True
        elif target.grid_charge is not None:
            entity, value, raise_immediately = self.grid_charge_entity, target.grid_charge, False
        else:
            self._force_write = False
            return
        if await self._write_number(
            entity, value, now, raise_immediately=raise_immediately, force=force
        ):
            self._force_write = False

    async def _keep_held(self, now: datetime) -> None:
        """Change nothing, but never keep charging from the grid during a hold."""
        mode_state = self.hass.states.get(self.mode_entity)
        if self.owned and _usable(mode_state) and _mode_name(mode_state) == MODE_GRID_CHARGE:
            await self._change_mode(MODE_BLOCK_DISCHARGE, now)

    async def _free_before_release(self, mode: str, now: datetime) -> bool:
        """Free the running limit before writing Auto; report whether it wrote.

        Should Auto not land (a stale mode, no reset button), the battery is
        then at least not left throttled.
        """
        if mode == MODE_DISCHARGE_LIMIT:
            return await self._write_number(
                self.discharge_entity, DISCHARGE_MAX, now, raise_immediately=True
            )
        if mode == MODE_GRID_CHARGE:
            return await self._write_number(
                self.grid_charge_entity, 0, now, raise_immediately=False
            )
        return False

    async def _change_mode(self, mode: str, now: datetime) -> None:
        """Write the mode and wait for it to show.

        fronius_modbus can keep a stale mode: after three attempts the Modbus
        control is reset.
        """
        if (
            mode == self._mode_written_value
            and self._mode_written is not None
            and now - self._mode_written < timedelta(seconds=MODE_RETRY_S)
        ):
            return
        if mode != self._mode_written_value:
            self._mode_attempts = 0
        if not self._write_allowed(now):
            return
        if self._backing_off("mode", now) or self._conflicting(mode, now):
            return
        if self._mode_attempts >= MODE_ATTEMPTS_BEFORE_RESET and self.reset_entity:
            _LOGGER.warning(
                "Mode %s did not show after %d attempts, resetting the Modbus control",
                mode,
                self._mode_attempts,
            )
            self._mode_attempts = 0
            self._mode_written = now
            await self._guarded("reset", self._call_button(self.reset_entity), now)
            return
        self._mode_attempts += 1
        self._mode_written = now
        self._mode_written_value = mode
        if mode == MODE_GRID_CHARGE:
            self._reconnect_until = now + timedelta(seconds=RECONNECT_S)
        if mode != MODE_AUTO:
            # From here on the integration may have changed the mode.
            await self._set_owned(True)
        self._count_mode_write(mode, now)
        await self._guarded("mode", self._call_mode(mode), now)

    def _conflicting(self, mode: str, now: datetime) -> bool:
        """Report whether ``mode`` has to wait: written again and again in vain.

        Another writer keeps changing it, or it never shows: 20, 40, 80 … s, at
        most MAX_RETRY_S. A different wanted mode is written at once.
        """
        extra = self._conflict_writes - CONFLICT_AFTER_WRITES
        if mode != self._conflict_mode or extra < 0 or self._conflict_written is None:
            return False
        wait = min(MODE_RETRY_S * 2 ** min(extra + 1, 10), MAX_RETRY_S)
        return now - self._conflict_written < timedelta(seconds=wait)

    def _count_mode_write(self, mode: str, now: datetime) -> None:
        """Count the writes of a mode since one last stayed; report a conflict."""
        if mode != self._conflict_mode:
            self._conflict_mode = mode
            self._conflict_writes = 0
        self._conflict_writes += 1
        self._conflict_written = now
        if self._conflict_writes < CONFLICT_AFTER_WRITES:
            return
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            self._issue_id,
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="mode_conflict",
            translation_placeholders={"entity": self.mode_entity, "mode": mode},
        )

    def _end_conflict(self) -> None:
        """Forget the counted writes and remove the repair hint."""
        self._conflict_mode = None
        self._conflict_writes = 0
        ir.async_delete_issue(self.hass, DOMAIN, self._issue_id)

    @property
    def _issue_id(self) -> str:
        return f"mode_conflict_{self.entry.entry_id}"

    async def _write_number(
        self,
        entity: str,
        target: float,
        now: datetime,
        *,
        raise_immediately: bool,
        force: bool = False,
    ) -> bool:
        """Write a number if needed; report whether a write was sent.

        ``force`` also writes what the entity already shows, without the
        tolerance and the rate limit of lowering.
        """
        state = self.hass.states.get(entity)
        if not _usable(state):
            return False
        minimum = float(state.attributes.get("min", 0))
        maximum = float(state.attributes.get("max", 100000))
        value = fit(target, minimum, maximum)
        current = _float(state)
        if not force and not should_write(
            current,
            value,
            minimum=minimum,
            maximum=maximum,
            raise_immediately=raise_immediately,
            last_lowered=self._last_lowered,
            now=now,
        ):
            return False
        if not self._write_allowed(now) or self._backing_off(entity, now):
            return False
        if raise_immediately and current is not None and 0 < value - current < WRITE_TOLERANCE_W:
            # a small raise: at once, with a reserve on top, so that the next
            # small ones are already covered
            value = min(value + RAISE_RESERVE_W, maximum)
        lowering = raise_immediately and current is not None and value < current
        if await self._guarded(entity, self._call_number(entity, value), now) and lowering:
            # a lowering that failed did not lower: the next try is not held back
            self._last_lowered = now
        return True

    def _write_allowed(self, now: datetime) -> bool:
        """Report whether the write gap has passed; if not, evaluate again after it."""
        if self._last_write is None or now - self._last_write >= timedelta(seconds=MIN_WRITE_GAP_S):
            return True
        if self._retry is None and not self._stopped:
            self._retry = async_call_later(self.hass, MIN_WRITE_GAP_S, self._on_retry)
        return False

    @callback
    def _on_retry(self, _now: datetime) -> None:
        self._retry = None
        self.schedule()

    def _backing_off(self, what: str, now: datetime) -> bool:
        """After a failure wait 4, 8, 16 … s, at most MAX_RETRY_S, before the next try."""
        if what not in self._failing:
            return False
        count, last = self._failing[what]
        wait = min(MIN_WRITE_GAP_S * 2**count, MAX_RETRY_S)
        return now - last < timedelta(seconds=wait)

    async def _guarded(self, what: str, call: Any, now: datetime) -> bool:
        """Run one write, count it, log a failure once until it works again.

        Report whether it landed.
        """
        self._last_write = now
        today = dt_util.as_local(now).date()
        if today != self._writes_day:
            self._writes_day = today
            self.writes_today = 0
        self.writes_today += 1
        try:
            await call
        except Exception as err:
            if what in self._failing:
                count = self._failing[what][0] + 1
                _LOGGER.debug("Write %s failed again (%d): %s", what, count, err)
            else:
                count = 1
                _LOGGER.error("Write %s failed: %s", what, err)
            self._failing[what] = (count, now)
            return False
        if self._failing.pop(what, None) is not None:
            _LOGGER.info("Write %s works again", what)
        return True

    async def _set_owned(self, owned: bool) -> None:
        if owned == self.owned:
            return
        self.owned = owned
        await self._store.async_save({"owned": owned})

    async def _call_mode(self, mode: str) -> None:
        """Write the mode in the naming the select uses."""
        state = self.hass.states.get(self.mode_entity)
        options = state.attributes.get("options", []) if state else []
        option = mode if mode in options else MODE_KEYS.get(mode, mode)
        await self._call_select(self.mode_entity, option)

    async def _call_select(self, entity: str, option: str) -> None:
        await self.hass.services.async_call(
            entity.split(".", maxsplit=1)[0],
            "select_option",
            {ATTR_ENTITY_ID: entity, "option": option},
            blocking=True,
        )

    async def _call_number(self, entity: str, value: float) -> None:
        await self.hass.services.async_call(
            entity.split(".", maxsplit=1)[0],
            "set_value",
            {ATTR_ENTITY_ID: entity, "value": value},
            blocking=True,
        )

    async def _call_button(self, entity: str) -> None:
        await self.hass.services.async_call(
            entity.split(".", maxsplit=1)[0], "press", {ATTR_ENTITY_ID: entity}, blocking=True
        )
