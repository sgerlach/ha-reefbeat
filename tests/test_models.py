"""Tests for ReefBeat API data models."""
import pytest
from custom_components.reefbeat.api.models import (
    TokenPair,
    Aquarium,
    Device,
    DeviceType,
    AtoDashboard,
    LightDashboard,
    PumpInfo,
    ReefRunDashboard,
    WaveStatus,
    ReefMatConfig,
    DoseHeadInfo,
    ReefDoseDashboard,
    Shortcut,
    ShortcutType,
)


class TestTokenPair:
    def test_from_api_response(self):
        raw = {
            "access_token": "abc123",
            "refresh_token": "refresh456",
            "expires_in": 3600,
        }
        token = TokenPair.from_api_response(raw)
        assert token.access_token == "abc123"
        assert token.refresh_token == "refresh456"
        assert token.expires_in == 3600


class TestAquarium:
    def test_from_api_response(self):
        raw = {"uid": "aq-001", "name": "Reef Tank", "system_model": "Reefer 350"}
        aquarium = Aquarium.from_api_response(raw)
        assert aquarium.uid == "aq-001"
        assert aquarium.name == "Reef Tank"
        assert aquarium.system_model == "Reefer 350"


class TestDevice:
    def test_from_api_response(self):
        raw = {
            "hw_id": "hw-001",
            "type": "RSATO",
            "name": "My ATO",
            "aquarium_uid": "aq-001",
        }
        device = Device.from_api_response(raw)
        assert device.hwid == "hw-001"
        assert device.device_type == DeviceType.ATO
        assert device.name == "My ATO"
        assert device.aquarium_uid == "aq-001"

    def test_unknown_device_type(self):
        raw = {
            "hw_id": "hw-099",
            "type": "RSNEW",
            "name": "Future Device",
            "aquarium_uid": "aq-001",
        }
        device = Device.from_api_response(raw)
        assert device.device_type == DeviceType.UNKNOWN


class TestAtoDashboard:
    def test_from_api_response(self):
        raw = {
            "ato_sensor": {"current_read": 26.2},
            "water_level": 85,
            "leak_sensor": {"leak_detected": False},
            "pump": {"state": "idle"},
            "daily_fill_count": 3,
            "total_volume": 450.5,
        }
        ato = AtoDashboard.from_api_response(raw)
        assert ato.water_temp == 26.2
        assert ato.water_level == 85
        assert ato.leak_detected is False
        assert ato.pump_state == "idle"
        assert ato.daily_fills == 3
        assert ato.total_volume == 450.5


class TestLightDashboard:
    def test_from_api_responses(self):
        manual = {"white": 21, "blue": 62, "moon": 0, "fan": 65, "temperature": 48.9}
        acclimation = {"enabled": False, "current_intensity_factor": 100}
        light = LightDashboard.from_api_responses(manual=manual, acclimation=acclimation)
        assert light.white_intensity == 21
        assert light.blue_intensity == 62
        assert light.moon_intensity == 0
        assert light.fan_speed == 65
        assert light.device_temp == 48.9
        assert light.acclimation_enabled is False
        assert light.acclimation_pct == 100

    def test_defaults(self):
        light = LightDashboard.from_api_responses(manual={}, acclimation={})
        assert light.white_intensity == 0
        assert light.device_temp == 0.0
        assert light.acclimation_enabled is False


class TestReefRunDashboard:
    def test_from_api_response(self):
        raw = {
            "pump_1": {
                "name": "Return",
                "type": "return",
                "state": "running",
                "intensity": 75,
                "temperature": 36.0,
            },
            "pump_2": {
                "name": "Skimmer",
                "type": "skimmer",
                "state": "running",
                "intensity": 90,
                "temperature": 37.2,
            },
        }
        run = ReefRunDashboard.from_api_response(raw)
        assert len(run.pumps) == 2
        assert run.pumps[0].name == "Return"
        assert run.pumps[0].intensity == 75
        assert run.pumps[1].name == "Skimmer"
        assert run.pumps[1].state == "running"


class TestWaveStatus:
    def test_from_api_response(self):
        raw = {
            "program_name": "Lagoon",
            "type": "nw",
            "forward_intensity": 80,
            "reverse_intensity": 60,
            "direction": "fw",
        }
        wave = WaveStatus.from_api_response(raw)
        assert wave.program_name == "Lagoon"
        assert wave.forward_intensity == 80
        assert wave.reverse_intensity == 60


class TestReefMatConfig:
    def test_from_api_response(self):
        raw = {
            "rolls_remaining": 12,
            "daily_usage": 2.5,
            "hourly_usage": 0.1,
        }
        mat = ReefMatConfig.from_api_response(raw)
        assert mat.rolls_remaining == 12
        assert mat.daily_usage == 2.5


class TestReefDoseDashboard:
    def test_from_api_response(self):
        raw = {
            "restore_settings": True,
            "is_active": False,
            "battery_level": "high",
            "heads": {
                "1": {
                    "supplement": "Reef Fusion 1",
                    "state": "on",
                    "auto_dosed_today": 5,
                    "daily_dose": 20.0,
                    "remaining_days": 21,
                    "stock_level": "high",
                    "daily_doses": 8,
                },
                "2": {
                    "supplement": "Reef Fusion 2",
                    "state": "on",
                    "auto_dosed_today": 3,
                    "daily_dose": 15.0,
                    "remaining_days": 28,
                    "stock_level": "high",
                    "daily_doses": 8,
                },
            },
        }
        dose = ReefDoseDashboard.from_api_response(raw)
        assert dose.is_active is False
        assert dose.battery_level == "high"
        assert len(dose.heads) == 2
        assert dose.heads[0].head_number == 1
        assert dose.heads[0].supplement == "Reef Fusion 1"
        assert dose.heads[0].state == "on"
        assert dose.heads[0].daily_dose == 20.0
        assert dose.heads[1].head_number == 2


class TestShortcut:
    def test_from_api_response(self):
        raw = {
            "name": "Feed",
            "code": "feeding_1",
            "type": "feed",
            "enabled": True,
            "is_default": True,
        }
        shortcut = Shortcut.from_api_response(raw)
        assert shortcut.shortcut_type == ShortcutType.FEED
        assert shortcut.enabled is True
        assert shortcut.code == "feeding_1"
        assert shortcut.name == "Feed"
        assert shortcut.is_default is True

    def test_from_api_response_disabled(self):
        raw = {
            "name": "Emergency",
            "code": "emergency_1",
            "type": "emergency",
            "enabled": False,
            "is_default": True,
        }
        shortcut = Shortcut.from_api_response(raw)
        assert shortcut.enabled is False
        assert shortcut.code == "emergency_1"
