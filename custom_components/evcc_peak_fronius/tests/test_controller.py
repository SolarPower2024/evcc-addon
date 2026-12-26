"""Tests of the integration against a fake fronius_modbus."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from typing import Any

import pytest
from freezegun.api import FrozenDateTimeFactory
from homeassistant.const import EVENT_HOMEASSISTANT_STOP, STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers import issue_registry as ir
from homeassistant.util import dt as dt_util
from pytest_homeassistant_custom_component.common import MockConfigEntry, async_fire_time_changed

from custom_components.evcc_peak_fronius import controller as controller_module
from custom_components.evcc_peak_fronius.const import DOMAIN

from .conftest import DISCHARGE, GRID_CHARGE, MODE, MODE_KEY_OPTIONS, FakeFronius

PREFIX = "evcc_peak_fronius"
START = "2026-10-25 12:01:00+00:00"


async def tick(hass: HomeAssistant, freezer: FrozenDateTimeFactory, seconds: float = 3) -> None:
    freezer.tick(timedelta(seconds=seconds))
    async_fire_time_changed(hass)
    await hass.async_block_till_done()


async def setup(
    hass: HomeAssistant, entry: MockConfigEntry, freezer: FrozenDateTimeFactory
) -> None:
    freezer.move_to(START)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


async def evcc(hass: HomeAssistant, **values: Any) -> None:
    """Write the inputs the way evcc does, through the own entities."""
    if "threshold" in values:
        await hass.services.async_call(
            "number",
            "set_value",
            {"entity_id": f"number.{PREFIX}_soc_threshold", "value": values["threshold"]},
            blocking=True,
        )
    if "request" in values:
        await hass.services.async_call(
            "select",
            "select_option",
            {"entity_id": f"select.{PREFIX}_request", "option": values["request"]},
            blocking=True,
        )
    if "grid_charge" in values:
        await hass.services.async_call(
            "number",
            "set_value",
            {"entity_id": f"number.{PREFIX}_grid_charge_power", "value": values["grid_charge"]},
            blocking=True,
        )
    if "on" in values:
        await hass.services.async_call(
            "switch",
            "turn_on" if values["on"] else "turn_off",
            {"entity_id": f"switch.{PREFIX}_peak_shaving"},
            blocking=True,
        )
    if "limit" in values:
        await hass.services.async_call(
            "number",
            "set_value",
            {"entity_id": f"number.{PREFIX}_limit", "value": values["limit"]},
            blocking=True,
        )
    await hass.async_block_till_done()


def status(hass: HomeAssistant) -> str:
    return hass.states.get(f"sensor.{PREFIX}_status").state


async def test_entities_and_idle_start(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Fixed English entity ids; without evcc nothing is written."""
    await setup(hass, mock_config_entry, freezer)
    for entity in (
        f"switch.{PREFIX}_peak_shaving",
        f"number.{PREFIX}_limit",
        f"number.{PREFIX}_soc_threshold",
        f"number.{PREFIX}_grid_charge_power",
        f"select.{PREFIX}_request",
    ):
        assert hass.states.get(entity) is not None, entity
    assert status(hass) == "no_evcc"
    await tick(hass, freezer, 10)
    assert fronius.take() == []


async def test_shaving_below_threshold(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Free above the threshold, only the excess below it, raise at once,
    lower at most every 10 s.
    """
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000)
    assert fronius.take() == [("mode", "Discharge Limit")]
    assert status(hass) == "free"

    fronius.measure(3000, 500, 15)
    await tick(hass, freezer)
    assert fronius.take() == [(DISCHARGE, 1500)]
    assert status(hass) == "shaving"

    fronius.measure(4000, 1500, 15)  # 4000 + 1500 - 2000
    await tick(hass, freezer)
    assert fronius.take() == [(DISCHARGE, 3500)]

    fronius.measure(2500, 3500, 15)  # 2500 + 3500 - 2000 = 4000: within tolerance? no, raise
    await tick(hass, freezer)
    assert fronius.take() == [(DISCHARGE, 4000)]

    fronius.measure(1500, 1000, 15)  # 500: lower, 6 s after the last lowering
    await tick(hass, freezer)
    assert fronius.take() == []
    await tick(hass, freezer, 5)
    assert fronius.take() == [(DISCHARGE, 500)]

    fronius.measure(1500, 500, 25)  # back above threshold + hysteresis
    await tick(hass, freezer)
    assert fronius.take() == [(DISCHARGE, 10000)]
    assert status(hass) == "free"


async def test_meter_outage_frees(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000)
    fronius.measure(3000, 500, 15)
    await tick(hass, freezer)
    fronius.take()
    hass.states.async_set("sensor.meter_power", STATE_UNAVAILABLE)
    await tick(hass, freezer, 11)
    assert fronius.take() == [(DISCHARGE, 10000)]
    assert status(hass) == "meter_outage"


async def test_heartbeat_releases_without_evcc(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The limit keeps its value into the next quarter; without a new write it
    shows 0 from 1 min (an evcc writing only changes writes again), the battery
    goes back to Auto 2 min in, a new write takes over again.
    """
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000)
    await tick(hass, freezer)
    fronius.take()
    assert float(hass.states.get(f"number.{PREFIX}_limit").state) == 2000

    freezer.move_to("2026-10-25 12:15:02+00:00")
    await tick(hass, freezer, 3)
    assert float(hass.states.get(f"number.{PREFIX}_limit").state) == 2000

    freezer.move_to("2026-10-25 12:15:58+00:00")
    await tick(hass, freezer, 3)
    assert float(hass.states.get(f"number.{PREFIX}_limit").state) == 0
    assert fronius.take() == []  # still in the grace

    freezer.move_to("2026-10-25 12:17:01+00:00")
    await tick(hass, freezer, 3)
    assert fronius.take() == [("mode", "Auto")]
    assert status(hass) == "no_evcc"

    await tick(hass, freezer)
    await evcc(hass, limit=2000)
    assert fronius.take() == [("mode", "Discharge Limit")]


async def test_grid_charge_and_hold(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, grid_charge=2345, request="grid_charge", limit=2000)
    assert fronius.take() == [("mode", "Charge from Grid")]
    await tick(hass, freezer, 5)
    assert fronius.take() == [(GRID_CHARGE, 2340)]
    assert status(hass) == "grid_charge"

    await tick(hass, freezer)
    await evcc(hass, request="hold")
    assert fronius.take() == [("mode", "Block Discharging")]  # peak shaving off

    await tick(hass, freezer)
    await evcc(hass, request="normal")
    assert fronius.take() == [("mode", "Auto")]
    assert status(hass) == "off"


async def test_unload_hands_back(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000)
    fronius.take()
    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert fronius.take() == [("mode", "Auto")]


async def test_unload_leaves_mode_it_does_not_hold(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    fronius.set_mode("PV Charge Limit")
    await setup(hass, mock_config_entry, freezer)
    assert await hass.config_entries.async_unload(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert fronius.take() == []
    assert hass.states.get(MODE).state == "PV Charge Limit"


async def test_restart_hands_back_held_mode(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Held before the restart and no evcc yet: back to Auto."""
    hass_storage[f"{DOMAIN}.{mock_config_entry.entry_id}"] = {
        "version": 1,
        "minor_version": 1,
        "key": f"{DOMAIN}.{mock_config_entry.entry_id}",
        "data": {"owned": True},
    }
    fronius.set_mode("Discharge Limit")
    await setup(hass, mock_config_entry, freezer)
    assert fronius.take() == [("mode", "Auto")]


async def test_unavailable_mode_is_not_written(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    hass.states.async_set(MODE, STATE_UNAVAILABLE)
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000)
    await tick(hass, freezer, 15)
    assert fronius.take() == []


async def test_stale_mode_resets_modbus_control(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A mode that does not show is written again every 10 s; after three
    attempts the Modbus control is reset.
    """
    fronius.mode_follows = False
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000)
    assert fronius.take() == [("mode", "Discharge Limit")]
    await tick(hass, freezer, 5)
    assert fronius.take() == []
    await tick(hass, freezer, 6)
    assert fronius.take() == [("mode", "Discharge Limit")]
    await tick(hass, freezer, 11)
    assert fronius.take() == [("mode", "Discharge Limit")]
    await tick(hass, freezer, 11)
    assert fronius.take() == [("reset", None)]
    await tick(hass, freezer, 11)
    assert fronius.take() == [("mode", "Discharge Limit")]
    assert hass.states.get(MODE).state == "Discharge Limit"


async def test_write_failure_does_not_stop(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
    caplog: Any,
) -> None:
    """A failing write is logged once and tried again."""

    async def broken(call: Any) -> None:
        raise ValueError("Discharge limit cannot be changed in the current storage mode")

    hass.services.async_register("input_number", "set_value", broken)
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000)
    fronius.measure(3000, 500, 15)
    await tick(hass, freezer)
    await tick(hass, freezer)
    assert caplog.text.count("Write input_number.discharge_limit failed") == 1
    assert status(hass) == "shaving"


async def test_release_frees_the_limit_before_auto(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Peak shaving off: first the discharge limit to the maximum, then Auto, so
    a mode that does not change still leaves the battery free.
    """
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000)
    fronius.measure(3000, 500, 15)
    await tick(hass, freezer)
    assert fronius.take() == [("mode", "Discharge Limit"), (DISCHARGE, 1500)]
    await tick(hass, freezer)
    await evcc(hass, on=False)
    assert fronius.take() == [(DISCHARGE, 10000)]
    await tick(hass, freezer)
    assert fronius.take() == [("mode", "Auto")]


async def test_numbers_written_after_own_mode_change(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The number entity can still show the value of before the mode change:
    the integration writes it once anyway.
    """
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000)
    fronius.measure(1000, 0, 15)  # nothing to cover: discharge 0
    await tick(hass, freezer)
    assert fronius.take() == [("mode", "Discharge Limit"), (DISCHARGE, 0)]
    fronius.numbers_follow_mode = False
    await tick(hass, freezer)
    await evcc(hass, on=False, request="hold")  # hold without peak shaving: block
    assert fronius.take() == [("mode", "Block Discharging")]
    await tick(hass, freezer)
    await evcc(hass, on=True)  # still held: no change of the mode
    await evcc(hass, request="normal")
    assert fronius.take() == [("mode", "Discharge Limit")]
    await tick(hass, freezer)
    # the entity still shows 0 as before the change, the target is 0 as well
    assert fronius.take() == [(DISCHARGE, 0)]
    await tick(hass, freezer, 5)
    assert fronius.take() == []


async def test_raise_below_tolerance_is_written(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000)
    fronius.measure(3000, 500, 15)
    await tick(hass, freezer)
    fronius.take()
    fronius.measure(3040, 1500, 15)  # 2540 -> raise of 1040, then 20 more
    await tick(hass, freezer)
    fronius.take()
    fronius.measure(3020, 2540, 15)  # 3560: +1020
    await tick(hass, freezer)
    fronius.take()
    fronius.measure(1040, 3560, 15)  # 2600: lower by 960, rate limited
    await tick(hass, freezer)
    fronius.take()
    fronius.measure(2020, 3560, 15)  # 3580: +20 above 3560 shown
    await tick(hass, freezer)
    assert fronius.take() == [(DISCHARGE, 3620)]  # 3580 plus the reserve of 40


async def test_limit_zero_by_hand_releases(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000)
    await tick(hass, freezer)
    fronius.take()
    await tick(hass, freezer)
    await evcc(hass, limit=0)
    assert fronius.take() == [("mode", "Auto")]
    assert status(hass) == "no_evcc"


async def test_same_limit_keeps_evcc_alive(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The time of the write is the sign of life: the same value written once per
    quarter keeps the battery controlled, the limit never shows 0.
    """
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000)
    await tick(hass, freezer)
    fronius.take()

    for quarter in ("12:15", "12:30", "12:45"):
        freezer.move_to(f"2026-10-25 {quarter}:20+00:00")
        await evcc(hass, limit=2000)
        for _ in range(4):
            await tick(hass, freezer, 30)
            assert float(hass.states.get(f"number.{PREFIX}_limit").state) == 2000
    assert ("mode", "Auto") not in fronius.take()
    assert status(hass) != "no_evcc"
    attrs = hass.states.get(f"sensor.{PREFIX}_status").attributes
    assert attrs["limit_written_at"].isoformat() == "2026-10-25T12:45:20+00:00"


async def test_limit_starts_expired_after_restart(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    await setup(hass, mock_config_entry, freezer)
    assert float(hass.states.get(f"number.{PREFIX}_limit").state) == 0


async def test_home_assistant_stop_hands_back(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
    caplog: Any,
) -> None:
    """Home Assistant stops: back to Auto, without a listener error."""
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000)
    fronius.measure(3000, 500, 15)
    await tick(hass, freezer)
    fronius.take()
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STOP)
    await hass.async_block_till_done()
    assert fronius.take() == [(DISCHARGE, 10000), ("mode", "Auto")]
    assert "Unable to remove unknown job listener" not in caplog.text


async def test_failing_write_backs_off(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A write that keeps failing is tried again 4, 8, 16 … s apart."""
    tries: list[float] = []

    async def broken(call: Any) -> None:
        tries.append(call.data["value"])
        raise ValueError("Discharge limit cannot be changed in the current storage mode")

    hass.services.async_register("input_number", "set_value", broken)
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000)
    fronius.measure(3000, 500, 15)
    for _ in range(20):  # 60 s
        await tick(hass, freezer)
        fronius.measure(3000, 500, 15)
    # 1st at once, then after 4, 8, 16, 32 s at the earliest
    assert 3 <= len(tries) <= 5


async def test_hold_with_peak_shaving_covers_peaks(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Hold from the battery mode script with peak shaving on: no block, only the
    excess over the limit, also above the threshold.
    """
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000)
    await tick(hass, freezer)
    fronius.take()
    await evcc(hass, request="hold")
    fronius.measure(1000, 0, 80)
    await tick(hass, freezer, 11)
    assert fronius.take() == [(DISCHARGE, 0)]
    assert status(hass) == "hold"
    fronius.measure(3500, 0, 80)
    await tick(hass, freezer)
    assert fronius.take() == [(DISCHARGE, 1500)]


async def test_two_battery_sensors(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    """fronius_modbus: storage discharge and charge power, both positive; the
    charge power is subtracted, an unknown one counts as a meter outage.
    """
    hass.states.async_set("sensor.battery_charge_power", "800")
    mock_config_entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        mock_config_entry,
        data={**mock_config_entry.data, "battery_charge_power": "sensor.battery_charge_power"},
    )
    freezer.move_to(START)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    await evcc(hass, threshold=20, on=True, limit=2000)
    fronius.measure(3000, 0, 15)  # 3000 + 0 - 800 - 2000 = 200
    await tick(hass, freezer)
    assert fronius.take() == [("mode", "Discharge Limit"), (DISCHARGE, 200)]
    hass.states.async_set("sensor.battery_charge_power", STATE_UNAVAILABLE)
    await tick(hass, freezer, 11)
    assert status(hass) == "meter_outage"


async def test_measurements_frozen_after_grid_charge(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    """After a switch to Charge from Grid fronius_modbus reconnects and repeats
    the last values for up to 30 s: a peak in that time gets the battery free.
    """
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000, grid_charge=2000, request="grid_charge")
    assert fronius.take() == [("mode", "Charge from Grid")]
    await tick(hass, freezer, 5)
    fronius.take()
    await evcc(hass, request="normal")  # a peak: evcc pauses grid charging
    fronius.measure(3000, 0, 15)
    await tick(hass, freezer, 3)
    await tick(hass, freezer, 3)
    assert status(hass) == "meter_outage"
    assert (DISCHARGE, 1000) not in fronius.take()
    await tick(hass, freezer, 25)  # 30 s after the switch the values count again
    fronius.measure(3000, 0, 15)
    await tick(hass, freezer, 11)
    assert status(hass) == "shaving"


async def test_select_with_translated_keys(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    """fronius_modbus 1.4 names the modes by keys: written and read as keys."""
    fronius.options = MODE_KEY_OPTIONS
    fronius.set_mode("auto")
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000)
    assert fronius.take() == [("mode", "discharge_limit")]
    assert status(hass) == "free"

    fronius.measure(3000, 500, 15)
    await tick(hass, freezer)
    assert fronius.take() == [(DISCHARGE, 1500)]  # the mode is recognised as set

    await tick(hass, freezer)
    await evcc(hass, request="hold", on=False)
    assert fronius.take() == [("mode", "block_discharging")]

    await tick(hass, freezer)
    await evcc(hass, request="normal")
    assert fronius.take() == [("mode", "auto")]


async def test_own_window(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """With the window switch on, the integration shaves against the rest budget
    of the quarter hour instead of evcc's limit; off by default.
    """
    # exact values: without the reserve on small raises, the window's limit creeps
    monkeypatch.setattr(controller_module, "RAISE_RESERVE_W", 0)
    await setup(hass, mock_config_entry, freezer)
    window = f"switch.{PREFIX}_window"
    assert hass.states.get(window).state == "off"
    attrs = hass.states.get(f"sensor.{PREFIX}_status").attributes
    assert attrs["window_enabled"] is False
    assert attrs["window_allowed_w"] is None

    await hass.services.async_call("switch", "turn_on", {"entity_id": window}, blocking=True)
    await evcc(hass, threshold=20, on=True, limit=2000)
    fronius.take()

    for key in ("import", "open", "allowed", "mean"):
        state = hass.states.get(f"sensor.{PREFIX}_window_{key}")
        assert state is not None, key
        assert state.state == "unknown", "untrusted until the first whole quarter"

    # a low import through 12:15, the new quarter is measured from its start
    while dt_util.utcnow() < datetime.fromisoformat("2026-10-25 12:16:00+00:00"):
        fronius.measure(500, 0, 50)
        await tick(hass, freezer, 5)
        if dt_util.utcnow().minute == 15 and dt_util.utcnow().second < 10:
            await evcc(hass, limit=2000)  # evcc's sign of life of the new quarter
    attrs = hass.states.get(f"sensor.{PREFIX}_status").attributes
    assert attrs["window_valid"] is True
    # 500 W for about a minute: (2000 W * 900 s - 500 W * 60 s) / 840 s = 2107 W
    assert 2050 < attrs["window_allowed_w"] < 2150, "budget left: more than the limit"
    assert attrs["window_start"] == datetime.fromisoformat("2026-10-25 12:15:00+00:00")
    assert attrs["window_budget_kwh"] == 0.5
    assert attrs["window_limit_w"] == 2000

    def sensor(key: str) -> float:
        return float(hass.states.get(f"sensor.{PREFIX}_window_{key}").state)

    assert sensor("allowed") == attrs["window_allowed_w"]
    assert sensor("import") == pytest.approx(500 * 60 / 3.6e6, abs=0.002)
    assert sensor("open") == pytest.approx(0.5 - sensor("import"), abs=0.001)
    # the reading crossing 12:15 counts whole for the new quarter (one sample)
    assert sensor("mean") == pytest.approx(500, abs=50)

    # below the threshold the battery covers only what exceeds the rest budget
    fronius.measure(3000, 0, 15)
    await tick(hass, freezer, 5)
    allowed = hass.states.get(f"sensor.{PREFIX}_status").attributes["window_allowed_w"]
    discharge = [v for e, v in fronius.take() if e == DISCHARGE]
    assert discharge, "a discharge limit was written"
    assert discharge[-1] < 1000, "less than against evcc's limit (3000 - 2000)"
    assert discharge[-1] == pytest.approx(3000 - allowed, abs=10)

    # switched off: evcc's limit again
    await hass.services.async_call("switch", "turn_off", {"entity_id": window}, blocking=True)
    fronius.measure(3000, 0, 15)
    await tick(hass, freezer, 5)
    assert [v for e, v in fronius.take() if e == DISCHARGE][-1] == 1000
    attrs = hass.states.get(f"sensor.{PREFIX}_status").attributes
    assert attrs["window_allowed_w"] is None
    # still measured with the switch off, for comparison
    assert attrs["window_cap_w"] is not None
    assert sensor("allowed") == attrs["window_cap_w"]


@pytest.mark.parametrize("failure", ["raises", "hangs"])
async def test_release_tries_auto_when_freeing_fails(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
    failure: str,
) -> None:
    """The discharge limit cannot be written: Auto is still written."""

    async def broken(call: Any) -> None:
        if failure == "hangs":
            await asyncio.Event().wait()
        raise ValueError("broken")

    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000)
    fronius.measure(3000, 500, 15)
    await tick(hass, freezer)
    fronius.take()
    hass.services.async_register("input_number", "set_value", broken)
    controller = mock_config_entry.runtime_data
    # unload: nothing evaluates any more, only the hand back writes
    release = hass.async_create_task(
        hass.config_entries.async_unload(mock_config_entry.entry_id)
    )
    for _ in range(5):
        await asyncio.sleep(0)
    if failure == "hangs":
        assert not release.done()
        freezer.tick(timedelta(seconds=9))  # the frozen clock also drives the timeout
    await release
    assert fronius.take() == [("mode", "Auto")]
    assert controller.owned is False


async def test_release_stays_owned_when_auto_fails(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:

    async def broken(call: Any) -> None:
        raise ValueError("broken")

    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000)
    fronius.take()
    hass.services.async_register("input_select", "select_option", broken)
    controller = mock_config_entry.runtime_data
    await controller.async_release()
    assert controller.owned is True


@pytest.mark.parametrize("value", ["nan", "inf", "-inf"])
@pytest.mark.parametrize("sensor", ["sensor.meter_power", "sensor.battery_power"])
async def test_non_finite_measurement_is_an_outage(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
    sensor: str,
    value: str,
) -> None:
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000)
    fronius.measure(3000, 500, 15)
    await tick(hass, freezer)
    fronius.take()
    hass.states.async_set(sensor, value)
    await tick(hass, freezer, 11)
    assert fronius.take() == [(DISCHARGE, 10000)]
    assert status(hass) == "meter_outage"


async def test_odd_maximum_is_not_written_again_and_again(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The entity rounds to 10 W: the free limit and the release still settle."""

    async def rounding(call: Any) -> None:
        fronius.calls.append((DISCHARGE, call.data["value"]))
        fronius.set_number(DISCHARGE, call.data["value"] // 10 * 10, 11059)

    await setup(hass, mock_config_entry, freezer)
    fronius.numbers_follow_mode = False
    fronius.set_number(DISCHARGE, 5000, 11059)
    hass.services.async_register("input_number", "set_value", rounding)
    await evcc(hass, threshold=20, on=True, limit=2000)
    await tick(hass, freezer)
    await tick(hass, freezer)
    fronius.take()
    for _ in range(5):
        await tick(hass, freezer)
    assert fronius.take() == []
    await evcc(hass, on=False)
    await tick(hass, freezer)
    assert fronius.take() == [("mode", "Auto")]


async def test_small_raises_are_bundled(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    """A creeping rise writes once with a reserve; the limit never lags behind
    what is needed, and the reserve alone is not taken back.
    """
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000)
    fronius.measure(3500, 0, 15)
    await tick(hass, freezer)
    assert fronius.take()[-1] == (DISCHARGE, 1500)

    writes = []
    for needed in (1510, 1520, 1530, 1540, 1550, 1560):
        fronius.measure(2000 + needed, 0, 15)
        await tick(hass, freezer)
        writes += fronius.take()
        assert float(hass.states.get(DISCHARGE).state) >= needed
    assert writes == [(DISCHARGE, 1550), (DISCHARGE, 1600)]
    await tick(hass, freezer, 15)
    assert fronius.take() == []


async def test_measurements_are_collected_before_evaluating(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Battery and grid power arrive one after the other: one evaluation, with
    both new values.
    """
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000)
    fronius.measure(3000, 500, 15)
    await tick(hass, freezer)
    fronius.take()

    monkeypatch.setattr(controller_module, "SETTLE_S", 0.25)
    controller = mock_config_entry.runtime_data
    freezer.tick(timedelta(seconds=3))
    # the battery takes over 1000 W: with the old grid value this looks like a peak
    hass.states.async_set("sensor.battery_power", "1500")
    await asyncio.sleep(0)
    assert fronius.take() == []
    hass.states.async_set("sensor.meter_power", "2000", force_update=True)
    for _ in range(3):
        freezer.tick(timedelta(seconds=0.3))  # the frozen clock also ends the wait
        await asyncio.sleep(0)
        await asyncio.sleep(0)
    await hass.async_block_till_done()
    assert controller.discharge_target == 1500
    assert fronius.take() == []


def conflict(hass: HomeAssistant, entry: MockConfigEntry) -> Any:
    return ir.async_get(hass).async_get_issue(DOMAIN, f"mode_conflict_{entry.entry_id}")


@pytest.mark.parametrize("second_writer", [True, False])
async def test_mode_conflict_backs_off_and_reports(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
    second_writer: bool,
) -> None:
    """Someone else keeps changing the mode, or it never shows: fewer and fewer
    writes and a repair hint, gone once the mode stays.
    """
    fronius.mode_follows = second_writer
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000)
    writes = 0
    for second in range(0, 600, 5):
        if second_writer:
            fronius.set_mode("Auto")
        else:
            fronius.mode_follows = False  # the reset does not help either
        await tick(hass, freezer, 5)
        if second % 300 == 0:
            await evcc(hass, limit=2000)
        writes += sum(e == "mode" for e, _ in fronius.take())
    # without backing off: one write every 10 s or more often
    assert 6 <= writes <= 12
    assert conflict(hass, mock_config_entry) is not None

    fronius.mode_follows = True
    for second in range(0, 600, 10):
        await tick(hass, freezer, 10)
        if second % 300 == 0:
            await evcc(hass, limit=2000)
    assert hass.states.get(MODE).state == "Discharge Limit"
    assert conflict(hass, mock_config_entry) is None


async def test_changing_requests_are_no_conflict(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000, grid_charge=2000)
    for _ in range(8):
        await tick(hass, freezer, 11)
        await evcc(hass, request="grid_charge")
        await tick(hass, freezer, 11)
        await evcc(hass, request="normal")
    assert conflict(hass, mock_config_entry) is None


async def test_meter_outage_during_hold_stays_held(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    """No measurement while holding: nothing is written; without evcc it is
    still released.
    """
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000, request="hold")
    fronius.measure(3000, 0, 80)
    await tick(hass, freezer)
    fronius.take()
    hass.states.async_set("sensor.meter_power", STATE_UNAVAILABLE)
    await tick(hass, freezer, 40)
    assert fronius.take() == []
    assert float(hass.states.get(DISCHARGE).state) == 1000
    assert status(hass) == "meter_outage"
    # not holding any more: free as before
    await evcc(hass, request="normal")
    assert fronius.take() == [(DISCHARGE, 10000)]

    await tick(hass, freezer)
    await evcc(hass, request="hold")
    freezer.move_to("2026-10-25 12:17:01+00:00")
    await tick(hass, freezer)
    assert fronius.take() == [("mode", "Auto")]


async def test_meter_outage_during_threshold_100_stays_held(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The hold of evcc's optimizer: threshold 100 %, request normal."""
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=100, on=True, limit=2000, request="normal")
    fronius.measure(1500, 0, 80)
    await tick(hass, freezer)
    fronius.take()
    hass.states.async_set("sensor.meter_power", STATE_UNAVAILABLE)
    await tick(hass, freezer, 40)
    assert fronius.take() == []
    assert float(hass.states.get(DISCHARGE).state) == 0
    # the threshold is back: free as before
    await evcc(hass, threshold=20)
    assert fronius.take() == [(DISCHARGE, 10000)]


async def test_hold_after_grid_charge_without_measurement_stops_charging(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    """The measurements are frozen after a switch to grid charging: a hold then
    must not leave the battery charging.
    """
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000, grid_charge=2000, request="grid_charge")
    await tick(hass, freezer, 5)
    fronius.take()
    await tick(hass, freezer)  # the write gap after the grid charge power
    await evcc(hass, request="hold")
    assert fronius.take() == [("mode", "Block Discharging")]
    await tick(hass, freezer, 5)
    assert fronius.take() == []
    await tick(hass, freezer, 25)  # measured again
    fronius.measure(3000, 0, 15)
    await tick(hass, freezer, 3)
    assert ("mode", "Discharge Limit") in fronius.take()


async def test_remove_deletes_the_stored_file(
    hass: HomeAssistant,
    hass_storage: dict[str, Any],
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    key = f"{DOMAIN}.{mock_config_entry.entry_id}"
    await setup(hass, mock_config_entry, freezer)
    await evcc(hass, threshold=20, on=True, limit=2000)
    assert key in hass_storage
    await hass.config_entries.async_remove(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert key not in hass_storage


OWN_IDS = {
    "peak_shaving": "switch",
    "window": "switch",
    "limit": "number",
    "soc_threshold": "number",
    "grid_charge_power": "number",
    "request": "select",
    "status": "sensor",
    "window_import": "sensor",
    "window_open": "sensor",
    "window_allowed": "sensor",
    "window_mean": "sensor",
}


def registered(hass: HomeAssistant, entry: MockConfigEntry) -> dict[str, str]:
    entities = er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)
    return {e.unique_id.removeprefix(f"{entry.entry_id}_"): e.entity_id for e in entities}


async def test_new_setup_in_german_gets_english_ids(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    hass.config.language = "de"
    await setup(hass, mock_config_entry, freezer)
    assert registered(hass, mock_config_entry) == {
        key: f"{platform}.{PREFIX}_{key}" for key, platform in OWN_IDS.items()
    }


async def test_registered_ids_are_never_changed(
    hass: HomeAssistant,
    mock_config_entry: MockConfigEntry,
    fronius: FakeFronius,
    freezer: FrozenDateTimeFactory,
) -> None:
    """Ids from an earlier setup (German names, renamed by hand) stay through an
    update and a reload.
    """
    hass.config.language = "de"
    mock_config_entry.add_to_hass(hass)
    registry = er.async_get(hass)
    before = {}
    for key, platform in OWN_IDS.items():
        before[key] = registry.async_get_or_create(
            platform,
            DOMAIN,
            f"{mock_config_entry.entry_id}_{key}",
            config_entry=mock_config_entry,
            suggested_object_id=f"{PREFIX}_deutsch_{key}",
        ).entity_id
    freezer.move_to(START)
    assert await hass.config_entries.async_setup(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert registered(hass, mock_config_entry) == before
    assert await hass.config_entries.async_reload(mock_config_entry.entry_id)
    await hass.async_block_till_done()
    assert registered(hass, mock_config_entry) == before
    for entity_id in before.values():
        assert hass.states.get(entity_id) is not None, entity_id
