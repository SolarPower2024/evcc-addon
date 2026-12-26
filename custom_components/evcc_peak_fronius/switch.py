"""Switches: peak shaving on or off (set by evcc), the own 15 minute window."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.const import STATE_ON
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity

from . import PeakConfigEntry
from .const import KEY_PEAK_SHAVING, KEY_WINDOW
from .entity import PeakEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: PeakConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Add the switches."""
    async_add_entities(
        [
            PeakSwitch(entry.runtime_data, SwitchEntityDescription(key=KEY_PEAK_SHAVING)),
            WindowSwitch(entry.runtime_data, SwitchEntityDescription(key=KEY_WINDOW)),
        ]
    )


class PeakSwitch(PeakEntity, SwitchEntity, RestoreEntity):
    """Peak shaving on/off."""

    _platform = "switch"

    async def async_added_to_hass(self) -> None:
        """Restore the last state."""
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) is not None:
            self.controller.enabled = last.state == STATE_ON

    @property
    def is_on(self) -> bool:
        """Return whether peak shaving is on."""
        return self.controller.enabled

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn peak shaving on."""
        self.controller.set_enabled(True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn peak shaving off."""
        self.controller.set_enabled(False)
        self.async_write_ha_state()


class WindowSwitch(PeakEntity, SwitchEntity, RestoreEntity):
    """The 15 minute window measured here (on) or by evcc (off, the default).

    On, the integration turns evcc's limit into the import the rest of the
    quarter hour may still draw, see fenster.py; evcc then writes the plain peak
    limit (setting "15-min-Messung: HA", evcc can set this switch itself).
    """

    _platform = "switch"

    async def async_added_to_hass(self) -> None:
        """Restore the last state."""
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) is not None:
            self.controller.window_enabled = last.state == STATE_ON

    @property
    def is_on(self) -> bool:
        """Return whether the window is measured here."""
        return self.controller.window_enabled

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Measure the window here."""
        self.controller.set_window_enabled(True)
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Take evcc's limit as is."""
        self.controller.set_window_enabled(False)
        self.async_write_ha_state()
