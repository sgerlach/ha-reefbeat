"""Base entity for ReefBeat integration."""
from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity, DataUpdateCoordinator

from .api.models import Device, DeviceType
from .const import DOMAIN

DEVICE_TYPE_MODELS: dict[DeviceType, str] = {
    DeviceType.ATO: "ReefATO+",
    DeviceType.LIGHT: "ReefLED",
    DeviceType.PUMP: "ReefRun",
    DeviceType.WAVE: "ReefWave",
    DeviceType.MAT: "ReefMat",
    DeviceType.DOSE: "ReefDose",
}


class ReefBeatEntity(CoordinatorEntity):
    """Base class for ReefBeat entities."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: DataUpdateCoordinator,
        device: Device,
        key: str,
    ) -> None:
        super().__init__(coordinator)
        self._device = device
        self._key = key
        self._attr_unique_id = f"reefbeat_{device.hwid}_{key}"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._device.hwid)},
            name=self._device.name,
            manufacturer="Red Sea",
            model=DEVICE_TYPE_MODELS.get(self._device.device_type, "Unknown"),
        )
