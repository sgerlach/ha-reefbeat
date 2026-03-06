"""Binary sensor entities for ReefBeat integration."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .api.models import Device, DeviceType
from .entity import ReefBeatEntity


@dataclass(frozen=True, kw_only=True)
class ReefBeatBinarySensorEntityDescription(BinarySensorEntityDescription):
    """Describe a ReefBeat binary sensor entity."""

    value_fn: Callable[[Any], bool]


# ---------------------------------------------------------------------------
# ATO binary sensor descriptions
# ---------------------------------------------------------------------------

ATO_BINARY_SENSORS: tuple[ReefBeatBinarySensorEntityDescription, ...] = (
    ReefBeatBinarySensorEntityDescription(
        key="leak_detected",
        translation_key="leak_detected",
        device_class=BinarySensorDeviceClass.MOISTURE,
        value_fn=lambda dashboard: dashboard.leak_detected,
    ),
    ReefBeatBinarySensorEntityDescription(
        key="pump_running",
        translation_key="pump_running",
        device_class=BinarySensorDeviceClass.RUNNING,
        value_fn=lambda dashboard: dashboard.pump_state == "running",
    ),
)


class ReefBeatBinarySensor(ReefBeatEntity, BinarySensorEntity):
    """A ReefBeat binary sensor entity."""

    entity_description: ReefBeatBinarySensorEntityDescription

    def __init__(
        self,
        coordinator: DataUpdateCoordinator,
        device: Device,
        description: ReefBeatBinarySensorEntityDescription,
        value_fn: Callable[[dict[str, Any]], bool],
    ) -> None:
        super().__init__(coordinator, device, description.key)
        self.entity_description = description
        self._value_fn = value_fn

    @property
    def is_on(self) -> bool:
        """Return True if the binary sensor is on."""
        return self._value_fn(self.coordinator.data)


def _create_ato_binary_sensors(
    coordinator: DataUpdateCoordinator,
    device: Device,
) -> list[ReefBeatBinarySensor]:
    """Create binary sensor entities for an ATO device."""
    hwid = device.hwid
    return [
        ReefBeatBinarySensor(
            coordinator=coordinator,
            device=device,
            description=desc,
            value_fn=lambda data, d=desc, h=hwid: d.value_fn(data["ato"][h]),
        )
        for desc in ATO_BINARY_SENSORS
    ]


def _create_pump_binary_sensors(
    coordinator: DataUpdateCoordinator,
    device: Device,
) -> list[ReefBeatBinarySensor]:
    """Create per-pump running binary sensors for a ReefRun device."""
    hwid = device.hwid
    dashboard = coordinator.data["pumps"][hwid]
    entities: list[ReefBeatBinarySensor] = []

    for idx, _pump in enumerate(dashboard.pumps):
        desc = ReefBeatBinarySensorEntityDescription(
            key=f"pump_{idx}_running",
            translation_key="pump_running",
            device_class=BinarySensorDeviceClass.RUNNING,
            value_fn=lambda pump_info: pump_info.state == "running",
        )
        entities.append(
            ReefBeatBinarySensor(
                coordinator=coordinator,
                device=device,
                description=desc,
                value_fn=lambda data, d=desc, h=hwid, i=idx: d.value_fn(
                    data["pumps"][h].pumps[i]
                ),
            )
        )

    return entities


def _create_dose_binary_sensors(
    coordinator: DataUpdateCoordinator,
    device: Device,
) -> list[ReefBeatBinarySensor]:
    """Create per-head running and container_low binary sensors for a dose device."""
    hwid = device.hwid
    dashboard = coordinator.data["dosers"][hwid]
    entities: list[ReefBeatBinarySensor] = []

    for head in dashboard.heads:
        num = head.head_number

        running_desc = ReefBeatBinarySensorEntityDescription(
            key=f"head_{num}_running",
            translation_key="dose_head_running",
            device_class=BinarySensorDeviceClass.RUNNING,
            value_fn=lambda head_info: head_info.state == "on",
        )
        entities.append(
            ReefBeatBinarySensor(
                coordinator=coordinator,
                device=device,
                description=running_desc,
                value_fn=lambda data, d=running_desc, h=hwid, n=num: d.value_fn(
                    next(
                        hd
                        for hd in data["dosers"][h].heads
                        if hd.head_number == n
                    )
                ),
            )
        )

        low_desc = ReefBeatBinarySensorEntityDescription(
            key=f"head_{num}_container_low",
            translation_key="dose_head_container_low",
            device_class=BinarySensorDeviceClass.PROBLEM,
            value_fn=lambda head_info: head_info.stock_level == "low",
        )
        entities.append(
            ReefBeatBinarySensor(
                coordinator=coordinator,
                device=device,
                description=low_desc,
                value_fn=lambda data, d=low_desc, h=hwid, n=num: d.value_fn(
                    next(
                        hd
                        for hd in data["dosers"][h].heads
                        if hd.head_number == n
                    )
                ),
            )
        )

    return entities


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up ReefBeat binary sensor entities from a config entry."""
    devices: list[Device] = entry.runtime_data["devices"]
    critical_coordinator = entry.runtime_data["critical_coordinator"]
    standard_coordinator = entry.runtime_data["standard_coordinator"]

    entities: list[ReefBeatBinarySensor] = []

    for device in devices:
        match device.device_type:
            case DeviceType.ATO:
                entities.extend(
                    _create_ato_binary_sensors(critical_coordinator, device)
                )
            case DeviceType.PUMP:
                entities.extend(
                    _create_pump_binary_sensors(standard_coordinator, device)
                )
            case DeviceType.DOSE:
                entities.extend(
                    _create_dose_binary_sensors(standard_coordinator, device)
                )

    async_add_entities(entities)
