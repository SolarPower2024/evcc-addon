"""Sensor: what the controller does right now."""

from __future__ import annotations

import math
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import EntityCategory, UnitOfEnergy, UnitOfPower
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from . import PeakConfigEntry
from .const import (
    KEY_STATUS,
    KEY_WINDOW_ALLOWED,
    KEY_WINDOW_IMPORT,
    KEY_WINDOW_MEAN,
    KEY_WINDOW_OPEN,
)
from .entity import PeakEntity
from .regelung import STATUSES


async def async_setup_entry(
    hass: HomeAssistant, entry: PeakConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    """Add the status sensor."""
    async_add_entities(
        [
            PeakStatus(
                entry.runtime_data,
                SensorEntityDescription(
                    key=KEY_STATUS,
                    device_class=SensorDeviceClass.ENUM,
                    options=STATUSES,
                    entity_category=EntityCategory.DIAGNOSTIC,
                ),
            ),
            *(
                WindowSensor(entry.runtime_data, description, value)
                for description, value in WINDOW_SENSORS
            ),
        ]
    )


def _energy(key: str) -> SensorEntityDescription:
    # the window's energy restarts every quarter: a measurement, not a meter
    return SensorEntityDescription(
        key=key,
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=3,
    )


def _power(key: str) -> SensorEntityDescription:
    return SensorEntityDescription(
        key=key,
        device_class=SensorDeviceClass.POWER,
        native_unit_of_measurement=UnitOfPower.WATT,
        state_class=SensorStateClass.MEASUREMENT,
        suggested_display_precision=0,
    )


#: the 15 minute window (fenster.py) as sensors, with the key of Window.values
WINDOW_SENSORS = (
    (_energy(KEY_WINDOW_IMPORT), "window_import_kwh"),
    (_energy(KEY_WINDOW_OPEN), "window_open_kwh"),
    (_power(KEY_WINDOW_ALLOWED), "window_cap_w"),
    (_power(KEY_WINDOW_MEAN), "window_mean_w"),
)


class PeakStatus(PeakEntity, SensorEntity):
    """Status with the discharge target and the writes of the day."""

    _platform = "sensor"

    @property
    def native_value(self) -> str:
        """Return the status."""
        return self.controller.status

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the details."""
        target = self.controller.discharge_target
        return {
            "discharge_target": None if target is None or math.isinf(target) else target,
            "owned": self.controller.owned,
            "writes_today": self.controller.writes_today,
            "limit_written_at": self.controller.limit_written_at,
            "window_enabled": self.controller.window_enabled,
            **self.controller.window.status(self.controller.limit, dt_util.utcnow()),
        }


class WindowSensor(PeakEntity, SensorEntity):
    """One value of the running quarter hour, shown with the switch on or off.

    Unknown while the quarter is not trusted (after a start, a gap or an
    outage, until the next quarter).
    """

    _platform = "sensor"

    def __init__(self, controller: Any, description: SensorEntityDescription, value: str) -> None:
        """Bind the sensor to one value of the window."""
        super().__init__(controller, description)
        self._value = value

    @property
    def native_value(self) -> float | None:
        """Return the value of the running quarter."""
        values = self.controller.window.values(self.controller.limit, dt_util.utcnow())
        return values[self._value]  # type: ignore[return-value]
