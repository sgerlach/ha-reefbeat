"""Switch entities for ReefBeat aquarium shortcuts."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api.models import Aquarium, Shortcut, ShortcutType
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

SHORTCUT_TYPES: tuple[ShortcutType, ...] = (
    ShortcutType.FEED,
    ShortcutType.MAINTENANCE,
    ShortcutType.EMERGENCY,
)

SHORTCUT_NAMES: dict[ShortcutType, str] = {
    ShortcutType.FEED: "Feed Mode",
    ShortcutType.MAINTENANCE: "Maintenance Mode",
    ShortcutType.EMERGENCY: "Emergency Stop",
}


class ReefBeatShortcutSwitch(CoordinatorEntity, SwitchEntity):
    """A switch entity representing an aquarium shortcut."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: Any,
        aquarium: Aquarium,
        shortcut_type: ShortcutType,
    ) -> None:
        """Initialize the shortcut switch."""
        super().__init__(coordinator)
        self._aquarium = aquarium
        self._shortcut_type = shortcut_type
        self._attr_unique_id = f"reefbeat_{aquarium.uid}_{shortcut_type.value}"
        self._attr_name = SHORTCUT_NAMES.get(shortcut_type, shortcut_type.value)

    @property
    def device_info(self) -> DeviceInfo:
        """Return device info for the virtual aquarium device."""
        return DeviceInfo(
            identifiers={(DOMAIN, self._aquarium.uid)},
            name=self._aquarium.name,
            manufacturer="Red Sea",
            model=self._aquarium.system_model,
        )

    @property
    def is_on(self) -> bool:
        """Return True if the shortcut is active."""
        shortcuts: list[Shortcut] = self.coordinator.data.get("shortcuts", [])
        for shortcut in shortcuts:
            if shortcut.shortcut_type == self._shortcut_type:
                return shortcut.enabled
        return False

    def _get_shortcut_code(self) -> str | None:
        """Find the shortcut code from coordinator data."""
        shortcuts: list[Shortcut] = self.coordinator.data.get("shortcuts", [])
        for shortcut in shortcuts:
            if shortcut.shortcut_type == self._shortcut_type:
                return shortcut.code
        return None

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Start the shortcut via the API."""
        code = self._get_shortcut_code()
        if code is None:
            _LOGGER.warning("No shortcut code found for %s", self._shortcut_type.value)
            return
        client = self.coordinator._client
        await client.start_shortcut(self._aquarium.uid, code)
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Stop the shortcut via the API."""
        code = self._get_shortcut_code()
        if code is None:
            _LOGGER.warning("No shortcut code found for %s", self._shortcut_type.value)
            return
        client = self.coordinator._client
        await client.stop_shortcut(self._aquarium.uid, code)
        await self.coordinator.async_request_refresh()


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up ReefBeat switch entities from a config entry."""
    aquariums: list[Aquarium] = entry.runtime_data["aquariums"]
    if not aquariums:
        return

    aquarium = aquariums[0]
    coordinator = entry.runtime_data["critical_coordinator"]

    entities = [
        ReefBeatShortcutSwitch(
            coordinator=coordinator,
            aquarium=aquarium,
            shortcut_type=shortcut_type,
        )
        for shortcut_type in SHORTCUT_TYPES
    ]

    async_add_entities(entities)
