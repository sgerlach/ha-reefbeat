"""Data models for ReefBeat API responses."""
from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class DeviceType(StrEnum):
    """ReefBeat device types."""

    ATO = "RSATO"
    LIGHT = "RSLED"
    PUMP = "RSRUN"
    WAVE = "RSWAVE"
    MAT = "RSMAT"
    DOSE = "RSDOSE"
    UNKNOWN = "UNKNOWN"

    @classmethod
    def _missing_(cls, value: object) -> DeviceType:
        return cls.UNKNOWN


class ShortcutType(StrEnum):
    """Aquarium shortcut types."""

    FEED = "feed"
    MAINTENANCE = "maintenance"
    EMERGENCY = "emergency"
    UNKNOWN = "unknown"

    @classmethod
    def _missing_(cls, value: object) -> ShortcutType:
        return cls.UNKNOWN


@dataclass(frozen=True)
class TokenPair:
    """OAuth2 token pair."""

    access_token: str
    refresh_token: str
    expires_in: int

    @classmethod
    def from_api_response(cls, data: dict) -> TokenPair:
        return cls(
            access_token=data["access_token"],
            refresh_token=data["refresh_token"],
            expires_in=data["expires_in"],
        )


@dataclass(frozen=True)
class Aquarium:
    """An aquarium/tank."""

    uid: str
    name: str
    system_model: str

    @classmethod
    def from_api_response(cls, data: dict) -> Aquarium:
        return cls(
            uid=data["uid"],
            name=data.get("name", ""),
            system_model=data.get("system_model", ""),
        )


@dataclass(frozen=True)
class Device:
    """A ReefBeat device."""

    hwid: str
    device_type: DeviceType
    name: str
    aquarium_uid: str

    @classmethod
    def from_api_response(cls, data: dict) -> Device:
        return cls(
            hwid=data["hw_id"],
            device_type=DeviceType(data.get("type", "UNKNOWN")),
            name=data.get("name", ""),
            aquarium_uid=data.get("aquarium_uid", ""),
        )


@dataclass(frozen=True)
class AtoDashboard:
    """ATO device dashboard data."""

    water_temp: float
    water_level: int
    leak_detected: bool
    pump_state: str
    daily_fills: int
    total_volume: float

    @classmethod
    def from_api_response(cls, data: dict) -> AtoDashboard:
        return cls(
            water_temp=data.get("ato_sensor", {}).get("current_read", 0.0),
            water_level=data.get("water_level", 0),
            leak_detected=data.get("leak_sensor", {}).get(
                "leak_detected", False
            ),
            pump_state=data.get("pump", {}).get("state", "unknown"),
            daily_fills=data.get("daily_fill_count", 0),
            total_volume=data.get("total_volume", 0.0),
        )


@dataclass(frozen=True)
class LightDashboard:
    """ReefLED dashboard data (combined from manual + acclimation endpoints)."""

    white_intensity: int
    blue_intensity: int
    moon_intensity: int
    fan_speed: int
    device_temp: float
    acclimation_enabled: bool
    acclimation_pct: int

    @classmethod
    def from_api_responses(cls, manual: dict, acclimation: dict) -> LightDashboard:
        return cls(
            white_intensity=manual.get("white", 0),
            blue_intensity=manual.get("blue", 0),
            moon_intensity=manual.get("moon", 0),
            fan_speed=manual.get("fan", 0),
            device_temp=manual.get("temperature", 0.0),
            acclimation_enabled=acclimation.get("enabled", False),
            acclimation_pct=acclimation.get("current_intensity_factor", 0),
        )


@dataclass(frozen=True)
class PumpInfo:
    """Individual pump within a ReefRun device."""

    name: str
    pump_type: str
    state: str
    intensity: int
    device_temp: float

    @classmethod
    def from_api_response(cls, data: dict) -> PumpInfo:
        return cls(
            name=data.get("name", ""),
            pump_type=data.get("type", ""),
            state=data.get("state", "unknown"),
            intensity=data.get("intensity", 0),
            device_temp=data.get("temperature", 0.0),
        )


@dataclass(frozen=True)
class ReefRunDashboard:
    """ReefRun pump dashboard data."""

    pumps: tuple[PumpInfo, ...]

    @classmethod
    def from_api_response(cls, data: dict) -> ReefRunDashboard:
        pumps = []
        for key in sorted(data.keys()):
            if key.startswith("pump_"):
                pumps.append(PumpInfo.from_api_response(data[key]))
        return cls(pumps=tuple(pumps))


@dataclass(frozen=True)
class WaveStatus:
    """ReefWave status data."""

    program_name: str
    wave_type: str
    forward_intensity: int
    reverse_intensity: int
    direction: str

    @classmethod
    def from_api_response(cls, data: dict) -> WaveStatus:
        return cls(
            program_name=data.get("program_name", ""),
            wave_type=data.get("type", ""),
            forward_intensity=data.get("forward_intensity", 0),
            reverse_intensity=data.get("reverse_intensity", 0),
            direction=data.get("direction", ""),
        )


@dataclass(frozen=True)
class ReefMatConfig:
    """ReefMat configuration data."""

    rolls_remaining: int
    daily_usage: float
    hourly_usage: float

    @classmethod
    def from_api_response(cls, data: dict) -> ReefMatConfig:
        return cls(
            rolls_remaining=data.get("rolls_remaining", 0),
            daily_usage=data.get("daily_usage", 0.0),
            hourly_usage=data.get("hourly_usage", 0.0),
        )


@dataclass(frozen=True)
class DoseHeadInfo:
    """Individual dosing head."""

    head_number: int
    supplement_name: str
    daily_volume: float
    total_volume: float
    running: bool
    container_low: bool
    calibration_factor: float
    next_dose_time: str

    @classmethod
    def from_api_response(cls, data: dict) -> DoseHeadInfo:
        return cls(
            head_number=data.get("head_number", 0),
            supplement_name=data.get("supplement_name", ""),
            daily_volume=data.get("daily_volume", 0.0),
            total_volume=data.get("total_volume", 0.0),
            running=data.get("running", False),
            container_low=data.get("container_low", False),
            calibration_factor=data.get("calibration_factor", 1.0),
            next_dose_time=data.get("next_dose_time", ""),
        )


@dataclass(frozen=True)
class ReefDoseDashboard:
    """ReefDose dashboard data."""

    heads: tuple[DoseHeadInfo, ...]

    @classmethod
    def from_api_response(cls, data: dict) -> ReefDoseDashboard:
        heads = tuple(
            DoseHeadInfo.from_api_response(h) for h in data.get("heads", [])
        )
        return cls(heads=heads)


@dataclass(frozen=True)
class Shortcut:
    """Aquarium shortcut (feed/maintenance/emergency)."""

    shortcut_type: ShortcutType
    enabled: bool
    code: str
    name: str
    is_default: bool

    @classmethod
    def from_api_response(cls, data: dict) -> Shortcut:
        return cls(
            shortcut_type=ShortcutType(data.get("type", "unknown")),
            enabled=data.get("enabled", False),
            code=data.get("code", ""),
            name=data.get("name", ""),
            is_default=data.get("is_default", False),
        )
