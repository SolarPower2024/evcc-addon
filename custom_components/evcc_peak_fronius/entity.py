"""Base entity of evcc Peak Fronius."""

from __future__ import annotations

from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity, EntityDescription

from .const import DOMAIN
from .controller import PeakController


class PeakEntity(Entity):
    """Common base: device, naming, controller updates.

    A new setup gets the fixed English entity ids the docs name. Registered
    entities keep their id, whatever it is (e.g. built from German names).
    """

    _platform: str  # the entity's domain, set by each platform

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, controller: PeakController, description: EntityDescription) -> None:
        """Bind the entity to the controller."""
        self.controller = controller
        self.entity_description = description
        self._attr_translation_key = description.key
        entry = controller.entry
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        registry = er.async_get(controller.hass)
        if registry.async_get_entity_id(self._platform, DOMAIN, self._attr_unique_id) is None:
            # only a suggestion for the first registration
            self.entity_id = f"{self._platform}.{DOMAIN}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="evcc fork",
            model="Peak shaving Fronius",
        )

    async def async_added_to_hass(self) -> None:
        """Follow the controller."""
        await super().async_added_to_hass()
        self.async_on_remove(self.controller.async_add_listener(self.async_write_ha_state))
