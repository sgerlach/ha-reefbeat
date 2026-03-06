"""Tests for ReefBeat button entities."""
from unittest.mock import AsyncMock, MagicMock

import pytest

from custom_components.reefbeat.api.models import (
    Device,
    DeviceType,
    DoseHeadInfo,
    ReefDoseDashboard,
)
from custom_components.reefbeat.button import async_setup_entry, ReefBeatDoseButton


@pytest.fixture
def dose_device():
    return Device(hwid="dose-001", device_type=DeviceType.DOSE, name="ReefDose", aquarium_uid="aq-001")


@pytest.fixture
def dose_dashboard():
    return ReefDoseDashboard(
        is_active=True,
        battery_level="high",
        heads=(
            DoseHeadInfo(head_number=1, supplement="Reef Fusion 1", state="on", auto_dosed_today=5, daily_dose=20.0, remaining_days=21, stock_level="high", daily_doses=8),
            DoseHeadInfo(head_number=2, supplement="Reef Fusion 2", state="on", auto_dosed_today=3, daily_dose=15.0, remaining_days=28, stock_level="high", daily_doses=8),
        ),
    )


def _make_entry(devices, dose_dashboard):
    entry = MagicMock()
    coordinator = MagicMock()
    coordinator.data = {"dosers": {devices[0].hwid: dose_dashboard}} if devices else {"dosers": {}}
    coordinator._client = AsyncMock()
    coordinator._client.trigger_manual_dose = AsyncMock(return_value={"success": True})
    coordinator.async_request_refresh = AsyncMock()
    entry.runtime_data = {
        "devices": devices,
        "aquariums": [],
        "critical_coordinator": MagicMock(),
        "standard_coordinator": coordinator,
    }
    return entry


class TestButtonCreation:
    async def test_creates_buttons_per_head(self, hass, dose_device, dose_dashboard):
        entry = _make_entry([dose_device], dose_dashboard)
        added = []
        await async_setup_entry(hass, entry, added.extend)
        assert len(added) == 2

    async def test_no_dose_devices_creates_nothing(self, hass):
        entry = MagicMock()
        entry.runtime_data = {
            "devices": [],
            "standard_coordinator": MagicMock(data={"dosers": {}}),
        }
        added = []
        await async_setup_entry(hass, entry, added.extend)
        assert len(added) == 0


class TestButtonPress:
    async def test_press_calls_manual_dose(self, hass, dose_device, dose_dashboard):
        entry = _make_entry([dose_device], dose_dashboard)
        added = []
        await async_setup_entry(hass, entry, added.extend)

        button = added[0]
        await button.async_press()

        coordinator = entry.runtime_data["standard_coordinator"]
        coordinator._client.trigger_manual_dose.assert_awaited_once_with("dose-001", 1, 1.0)
        coordinator.async_request_refresh.assert_awaited()
