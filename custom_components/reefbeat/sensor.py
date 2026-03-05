"""Sensor entities for ReefBeat integration."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import PERCENTAGE, UnitOfTemperature, UnitOfVolume
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .api.models import Device, DeviceType
from .entity import ReefBeatEntity


@dataclass(frozen=True, kw_only=True)
class ReefBeatSensorEntityDescription(SensorEntityDescription):
    """Describe a ReefBeat sensor entity."""

    value_fn: Callable[[Any], Any]


# ---------------------------------------------------------------------------
# ATO sensor descriptions
# ---------------------------------------------------------------------------

ATO_SENSORS: tuple[ReefBeatSensorEntityDescription, ...] = (
    ReefBeatSensorEntityDescription(
        key="water_temperature",
        translation_key="water_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda dashboard: dashboard.water_temp,
    ),
    ReefBeatSensorEntityDescription(
        key="water_level",
        translation_key="water_level",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda dashboard: dashboard.water_level,
    ),
    ReefBeatSensorEntityDescription(
        key="daily_fill_count",
        translation_key="daily_fill_count",
        native_unit_of_measurement="fills",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda dashboard: dashboard.daily_fills,
    ),
    ReefBeatSensorEntityDescription(
        key="total_volume_used",
        translation_key="total_volume_used",
        native_unit_of_measurement=UnitOfVolume.MILLILITERS,
        device_class=SensorDeviceClass.VOLUME,
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda dashboard: dashboard.total_volume,
    ),
)

# ---------------------------------------------------------------------------
# Light sensor descriptions
# ---------------------------------------------------------------------------

LIGHT_SENSORS: tuple[ReefBeatSensorEntityDescription, ...] = (
    ReefBeatSensorEntityDescription(
        key="white_intensity",
        translation_key="white_intensity",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda dashboard: dashboard.white_intensity,
    ),
    ReefBeatSensorEntityDescription(
        key="blue_intensity",
        translation_key="blue_intensity",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda dashboard: dashboard.blue_intensity,
    ),
    ReefBeatSensorEntityDescription(
        key="moon_intensity",
        translation_key="moon_intensity",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda dashboard: dashboard.moon_intensity,
    ),
    ReefBeatSensorEntityDescription(
        key="color_temperature",
        translation_key="color_temperature",
        native_unit_of_measurement="K",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda dashboard: dashboard.color_temp,
    ),
    ReefBeatSensorEntityDescription(
        key="fan_speed",
        translation_key="fan_speed",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda dashboard: dashboard.fan_speed,
    ),
    ReefBeatSensorEntityDescription(
        key="device_temperature",
        translation_key="device_temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda dashboard: dashboard.device_temp,
    ),
    ReefBeatSensorEntityDescription(
        key="acclimation_progress",
        translation_key="acclimation_progress",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda dashboard: dashboard.acclimation_pct,
    ),
)

# ---------------------------------------------------------------------------
# Per-pump sensor description templates
# ---------------------------------------------------------------------------

_PUMP_INTENSITY_TEMPLATE = ReefBeatSensorEntityDescription(
    key="pump_{idx}_intensity",
    translation_key="pump_intensity",
    native_unit_of_measurement=PERCENTAGE,
    state_class=SensorStateClass.MEASUREMENT,
    value_fn=lambda pump_info: pump_info.intensity,
)

_PUMP_TEMP_TEMPLATE = ReefBeatSensorEntityDescription(
    key="pump_{idx}_device_temperature",
    translation_key="pump_device_temperature",
    native_unit_of_measurement=UnitOfTemperature.CELSIUS,
    device_class=SensorDeviceClass.TEMPERATURE,
    state_class=SensorStateClass.MEASUREMENT,
    value_fn=lambda pump_info: pump_info.device_temp,
)

# ---------------------------------------------------------------------------
# Wave sensor descriptions
# ---------------------------------------------------------------------------

WAVE_SENSORS: tuple[ReefBeatSensorEntityDescription, ...] = (
    ReefBeatSensorEntityDescription(
        key="forward_intensity",
        translation_key="forward_intensity",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda status: status.forward_intensity,
    ),
    ReefBeatSensorEntityDescription(
        key="reverse_intensity",
        translation_key="reverse_intensity",
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda status: status.reverse_intensity,
    ),
    ReefBeatSensorEntityDescription(
        key="program_name",
        translation_key="program_name",
        value_fn=lambda status: status.program_name,
    ),
)

# ---------------------------------------------------------------------------
# Mat sensor descriptions
# ---------------------------------------------------------------------------

MAT_SENSORS: tuple[ReefBeatSensorEntityDescription, ...] = (
    ReefBeatSensorEntityDescription(
        key="rolls_remaining",
        translation_key="rolls_remaining",
        native_unit_of_measurement="rolls",
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda config: config.rolls_remaining,
    ),
    ReefBeatSensorEntityDescription(
        key="daily_roll_usage",
        translation_key="daily_roll_usage",
        native_unit_of_measurement="rolls",
        state_class=SensorStateClass.TOTAL_INCREASING,
        value_fn=lambda config: config.daily_usage,
    ),
)

# ---------------------------------------------------------------------------
# Per-head dose sensor description templates
# ---------------------------------------------------------------------------

_DOSE_SUPPLEMENT_NAME_TEMPLATE = ReefBeatSensorEntityDescription(
    key="head_{num}_supplement_name",
    translation_key="dose_supplement_name",
    value_fn=lambda head: head.supplement_name,
)

_DOSE_DAILY_VOLUME_TEMPLATE = ReefBeatSensorEntityDescription(
    key="head_{num}_daily_dose_volume",
    translation_key="dose_daily_volume",
    native_unit_of_measurement=UnitOfVolume.MILLILITERS,
    device_class=SensorDeviceClass.VOLUME,
    state_class=SensorStateClass.TOTAL_INCREASING,
    value_fn=lambda head: head.daily_volume,
)

_DOSE_TOTAL_VOLUME_TEMPLATE = ReefBeatSensorEntityDescription(
    key="head_{num}_total_volume_dosed",
    translation_key="dose_total_volume",
    native_unit_of_measurement=UnitOfVolume.MILLILITERS,
    device_class=SensorDeviceClass.VOLUME,
    state_class=SensorStateClass.TOTAL_INCREASING,
    value_fn=lambda head: head.total_volume,
)

_DOSE_CALIBRATION_TEMPLATE = ReefBeatSensorEntityDescription(
    key="head_{num}_calibration_factor",
    translation_key="dose_calibration_factor",
    native_unit_of_measurement="mL/s",
    state_class=SensorStateClass.MEASUREMENT,
    value_fn=lambda head: head.calibration_factor,
)

_DOSE_NEXT_TIME_TEMPLATE = ReefBeatSensorEntityDescription(
    key="head_{num}_next_dose_time",
    translation_key="dose_next_time",
    device_class=SensorDeviceClass.TIMESTAMP,
    value_fn=lambda head: head.next_dose_time,
)


def _make_pump_descriptions(
    idx: int,
) -> tuple[ReefBeatSensorEntityDescription, ...]:
    """Create sensor descriptions for a single pump by index."""
    return (
        ReefBeatSensorEntityDescription(
            key=f"pump_{idx}_intensity",
            translation_key="pump_intensity",
            native_unit_of_measurement=PERCENTAGE,
            state_class=SensorStateClass.MEASUREMENT,
            value_fn=_PUMP_INTENSITY_TEMPLATE.value_fn,
        ),
        ReefBeatSensorEntityDescription(
            key=f"pump_{idx}_device_temperature",
            translation_key="pump_device_temperature",
            native_unit_of_measurement=UnitOfTemperature.CELSIUS,
            device_class=SensorDeviceClass.TEMPERATURE,
            state_class=SensorStateClass.MEASUREMENT,
            value_fn=_PUMP_TEMP_TEMPLATE.value_fn,
        ),
    )


def _make_dose_head_descriptions(
    head_number: int,
) -> tuple[ReefBeatSensorEntityDescription, ...]:
    """Create sensor descriptions for a single dose head."""
    return (
        ReefBeatSensorEntityDescription(
            key=f"head_{head_number}_supplement_name",
            translation_key="dose_supplement_name",
            value_fn=_DOSE_SUPPLEMENT_NAME_TEMPLATE.value_fn,
        ),
        ReefBeatSensorEntityDescription(
            key=f"head_{head_number}_daily_dose_volume",
            translation_key="dose_daily_volume",
            native_unit_of_measurement=UnitOfVolume.MILLILITERS,
            device_class=SensorDeviceClass.VOLUME,
            state_class=SensorStateClass.TOTAL_INCREASING,
            value_fn=_DOSE_DAILY_VOLUME_TEMPLATE.value_fn,
        ),
        ReefBeatSensorEntityDescription(
            key=f"head_{head_number}_total_volume_dosed",
            translation_key="dose_total_volume",
            native_unit_of_measurement=UnitOfVolume.MILLILITERS,
            device_class=SensorDeviceClass.VOLUME,
            state_class=SensorStateClass.TOTAL_INCREASING,
            value_fn=_DOSE_TOTAL_VOLUME_TEMPLATE.value_fn,
        ),
        ReefBeatSensorEntityDescription(
            key=f"head_{head_number}_calibration_factor",
            translation_key="dose_calibration_factor",
            native_unit_of_measurement="mL/s",
            state_class=SensorStateClass.MEASUREMENT,
            value_fn=_DOSE_CALIBRATION_TEMPLATE.value_fn,
        ),
        ReefBeatSensorEntityDescription(
            key=f"head_{head_number}_next_dose_time",
            translation_key="dose_next_time",
            device_class=SensorDeviceClass.TIMESTAMP,
            value_fn=_DOSE_NEXT_TIME_TEMPLATE.value_fn,
        ),
    )


class ReefBeatSensor(ReefBeatEntity, SensorEntity):
    """A ReefBeat sensor entity."""

    entity_description: ReefBeatSensorEntityDescription

    def __init__(
        self,
        coordinator: DataUpdateCoordinator,
        device: Device,
        description: ReefBeatSensorEntityDescription,
        value_fn: Callable[[dict[str, Any]], Any],
    ) -> None:
        super().__init__(coordinator, device, description.key)
        self.entity_description = description
        self._value_fn = value_fn

    @property
    def native_value(self) -> Any:
        """Return the sensor value from coordinator data."""
        return self._value_fn(self.coordinator.data)


def _create_ato_sensors(
    coordinator: DataUpdateCoordinator,
    device: Device,
) -> list[ReefBeatSensor]:
    """Create sensor entities for an ATO device."""
    hwid = device.hwid
    return [
        ReefBeatSensor(
            coordinator=coordinator,
            device=device,
            description=desc,
            value_fn=lambda data, d=desc, h=hwid: d.value_fn(data["ato"][h]),
        )
        for desc in ATO_SENSORS
    ]


def _create_light_sensors(
    coordinator: DataUpdateCoordinator,
    device: Device,
) -> list[ReefBeatSensor]:
    """Create sensor entities for a light device."""
    hwid = device.hwid
    return [
        ReefBeatSensor(
            coordinator=coordinator,
            device=device,
            description=desc,
            value_fn=lambda data, d=desc, h=hwid: d.value_fn(data["lights"][h]),
        )
        for desc in LIGHT_SENSORS
    ]


def _create_pump_sensors(
    coordinator: DataUpdateCoordinator,
    device: Device,
) -> list[ReefBeatSensor]:
    """Create per-pump sensor entities for a ReefRun device."""
    hwid = device.hwid
    dashboard = coordinator.data["pumps"][hwid]
    entities: list[ReefBeatSensor] = []

    for idx, _pump in enumerate(dashboard.pumps):
        for desc in _make_pump_descriptions(idx):
            entities.append(
                ReefBeatSensor(
                    coordinator=coordinator,
                    device=device,
                    description=desc,
                    value_fn=lambda data, d=desc, h=hwid, i=idx: d.value_fn(
                        data["pumps"][h].pumps[i]
                    ),
                )
            )

    return entities


def _create_wave_sensors(
    coordinator: DataUpdateCoordinator,
    device: Device,
) -> list[ReefBeatSensor]:
    """Create sensor entities for a wave device."""
    hwid = device.hwid
    return [
        ReefBeatSensor(
            coordinator=coordinator,
            device=device,
            description=desc,
            value_fn=lambda data, d=desc, h=hwid: d.value_fn(data["waves"][h]),
        )
        for desc in WAVE_SENSORS
    ]


def _create_mat_sensors(
    coordinator: DataUpdateCoordinator,
    device: Device,
) -> list[ReefBeatSensor]:
    """Create sensor entities for a mat device."""
    hwid = device.hwid
    return [
        ReefBeatSensor(
            coordinator=coordinator,
            device=device,
            description=desc,
            value_fn=lambda data, d=desc, h=hwid: d.value_fn(data["mats"][h]),
        )
        for desc in MAT_SENSORS
    ]


def _create_dose_sensors(
    coordinator: DataUpdateCoordinator,
    device: Device,
) -> list[ReefBeatSensor]:
    """Create per-head sensor entities for a dose device."""
    hwid = device.hwid
    dashboard = coordinator.data["dosers"][hwid]
    entities: list[ReefBeatSensor] = []

    for head in dashboard.heads:
        num = head.head_number
        for desc in _make_dose_head_descriptions(num):
            entities.append(
                ReefBeatSensor(
                    coordinator=coordinator,
                    device=device,
                    description=desc,
                    value_fn=lambda data, d=desc, h=hwid, n=num: d.value_fn(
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
    """Set up ReefBeat sensor entities from a config entry."""
    devices: list[Device] = entry.runtime_data["devices"]
    critical_coordinator = entry.runtime_data["critical_coordinator"]
    standard_coordinator = entry.runtime_data["standard_coordinator"]

    entities: list[ReefBeatSensor] = []

    for device in devices:
        match device.device_type:
            case DeviceType.ATO:
                entities.extend(
                    _create_ato_sensors(critical_coordinator, device)
                )
            case DeviceType.LIGHT:
                entities.extend(
                    _create_light_sensors(standard_coordinator, device)
                )
            case DeviceType.PUMP:
                entities.extend(
                    _create_pump_sensors(standard_coordinator, device)
                )
            case DeviceType.WAVE:
                entities.extend(
                    _create_wave_sensors(standard_coordinator, device)
                )
            case DeviceType.MAT:
                entities.extend(
                    _create_mat_sensors(standard_coordinator, device)
                )
            case DeviceType.DOSE:
                entities.extend(
                    _create_dose_sensors(standard_coordinator, device)
                )

    async_add_entities(entities)
