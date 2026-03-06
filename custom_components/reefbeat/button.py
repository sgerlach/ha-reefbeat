"""Button entities for ReefBeat integration."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .api.models import Device, DeviceType
from .entity import ReefBeatEntity

_LOGGER = logging.getLogger(__name__)

DEFAULT_MANUAL_DOSE_VOLUME = 1.0


class ReefBeatDoseButton(ReefBeatEntity, ButtonEntity):
    """A button to trigger manual dosing for a specific head."""

    def __init__(
        self,
        coordinator: DataUpdateCoordinator,
        device: Device,
        head_number: int,
        supplement: str,
    ) -> None:
        key = f"head_{head_number}_manual_dose"
        super().__init__(coordinator, device, key)
        self._head_number = head_number
        self._attr_name = f"Head {head_number} Manual Dose ({supplement})"

    async def async_press(self) -> None:
        """Trigger a manual dose."""
        client = self.coordinator._client
        await client.trigger_manual_dose(
            self._device.hwid,
            self._head_number,
            DEFAULT_MANUAL_DOSE_VOLUME,
        )
        await self.coordinator.async_request_refresh()


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up ReefBeat button entities from a config entry."""
    devices: list[Device] = entry.runtime_data["devices"]
    standard_coordinator = entry.runtime_data["standard_coordinator"]

    entities: list[ReefBeatDoseButton] = []

    for device in devices:
        if device.device_type == DeviceType.DOSE:
            dashboard = standard_coordinator.data["dosers"].get(device.hwid)
            if dashboard:
                for head in dashboard.heads:
                    entities.append(
                        ReefBeatDoseButton(
                            coordinator=standard_coordinator,
                            device=device,
                            head_number=head.head_number,
                            supplement=head.supplement,
                        )
                    )

    async_add_entities(entities)
