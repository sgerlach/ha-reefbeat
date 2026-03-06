"""Tests for ReefBeat data update coordinators."""
import pytest
from unittest.mock import AsyncMock

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import UpdateFailed

from custom_components.reefbeat.coordinator import (
    ReefBeatCriticalCoordinator,
    ReefBeatStandardCoordinator,
)
from custom_components.reefbeat.api.client import (
    ReefBeatAuthError,
    ReefBeatConnectionError,
)
from custom_components.reefbeat.api.models import (
    AtoDashboard,
    Device,
    DeviceType,
    LightDashboard,
    ReefDoseDashboard,
    ReefMatConfig,
    ReefRunDashboard,
    Shortcut,
    ShortcutType,
    WaveStatus,
)


@pytest.fixture
def mock_client():
    """Return an AsyncMock API client."""
    return AsyncMock()


@pytest.fixture
def ato_device():
    """Return an ATO device fixture."""
    return Device(
        hwid="ato-001",
        device_type=DeviceType.ATO,
        name="ATO",
        aquarium_uid="aq-001",
    )


@pytest.fixture
def light_device():
    """Return a light device fixture."""
    return Device(
        hwid="led-001",
        device_type=DeviceType.LIGHT,
        name="ReefLED",
        aquarium_uid="aq-001",
    )


@pytest.fixture
def pump_device():
    """Return a pump device fixture."""
    return Device(
        hwid="pump-001",
        device_type=DeviceType.PUMP,
        name="ReefRun",
        aquarium_uid="aq-001",
    )


@pytest.fixture
def wave_device():
    """Return a wave device fixture."""
    return Device(
        hwid="wave-001",
        device_type=DeviceType.WAVE,
        name="ReefWave",
        aquarium_uid="aq-001",
    )


@pytest.fixture
def mat_device():
    """Return a mat device fixture."""
    return Device(
        hwid="mat-001",
        device_type=DeviceType.MAT,
        name="ReefMat",
        aquarium_uid="aq-001",
    )


@pytest.fixture
def dose_device():
    """Return a dose device fixture."""
    return Device(
        hwid="dose-001",
        device_type=DeviceType.DOSE,
        name="ReefDose",
        aquarium_uid="aq-001",
    )


class TestCriticalCoordinator:
    """Tests for ReefBeatCriticalCoordinator."""

    async def test_fetches_ato_and_shortcuts(
        self, hass: HomeAssistant, mock_client, ato_device
    ):
        """Test that critical coordinator fetches ATO dashboard and shortcuts."""
        mock_client.get_ato_dashboard = AsyncMock(
            return_value=AtoDashboard(
                water_temp=26.5,
                water_level=90,
                leak_detected=False,
                pump_state="idle",
                daily_fills=2,
                total_volume=300.0,
            )
        )
        mock_client.get_shortcuts = AsyncMock(
            return_value=[Shortcut(shortcut_type=ShortcutType.FEED, enabled=False, code="feeding_1", name="Feed", is_default=True)]
        )

        coordinator = ReefBeatCriticalCoordinator(
            hass=hass,
            client=mock_client,
            aquarium_uid="aq-001",
            devices=[ato_device],
        )

        data = await coordinator._async_update_data()

        assert "ato-001" in data["ato"]
        assert data["ato"]["ato-001"].water_temp == 26.5
        assert len(data["shortcuts"]) == 1

    async def test_skips_non_ato_devices(
        self, hass: HomeAssistant, mock_client, ato_device, light_device
    ):
        """Test that critical coordinator only fetches ATO devices."""
        mock_client.get_ato_dashboard = AsyncMock(
            return_value=AtoDashboard(
                water_temp=25.0,
                water_level=80,
                leak_detected=False,
                pump_state="idle",
                daily_fills=0,
                total_volume=0.0,
            )
        )
        mock_client.get_shortcuts = AsyncMock(return_value=[])

        coordinator = ReefBeatCriticalCoordinator(
            hass=hass,
            client=mock_client,
            aquarium_uid="aq-001",
            devices=[ato_device, light_device],
        )

        data = await coordinator._async_update_data()

        mock_client.get_ato_dashboard.assert_called_once_with("ato-001")
        assert "ato-001" in data["ato"]
        assert len(data["ato"]) == 1

    async def test_auth_error_raises_config_entry_auth_failed(
        self, hass: HomeAssistant, mock_client, ato_device
    ):
        """Test that ReefBeatAuthError is translated to ConfigEntryAuthFailed."""
        mock_client.get_ato_dashboard = AsyncMock(
            side_effect=ReefBeatAuthError("expired")
        )
        mock_client.get_shortcuts = AsyncMock(return_value=[])

        coordinator = ReefBeatCriticalCoordinator(
            hass=hass,
            client=mock_client,
            aquarium_uid="aq-001",
            devices=[ato_device],
        )

        with pytest.raises(ConfigEntryAuthFailed):
            await coordinator._async_update_data()

    async def test_connection_error_raises_update_failed(
        self, hass: HomeAssistant, mock_client, ato_device
    ):
        """Test that ReefBeatConnectionError is translated to UpdateFailed."""
        mock_client.get_ato_dashboard = AsyncMock(
            side_effect=ReefBeatConnectionError("timeout")
        )
        mock_client.get_shortcuts = AsyncMock(return_value=[])

        coordinator = ReefBeatCriticalCoordinator(
            hass=hass,
            client=mock_client,
            aquarium_uid="aq-001",
            devices=[ato_device],
        )

        with pytest.raises(UpdateFailed):
            await coordinator._async_update_data()

    async def test_no_ato_devices_returns_empty_ato_dict(
        self, hass: HomeAssistant, mock_client, light_device
    ):
        """Test coordinator with no ATO devices returns empty ato dict."""
        mock_client.get_shortcuts = AsyncMock(return_value=[])

        coordinator = ReefBeatCriticalCoordinator(
            hass=hass,
            client=mock_client,
            aquarium_uid="aq-001",
            devices=[light_device],
        )

        data = await coordinator._async_update_data()

        assert data["ato"] == {}
        assert data["shortcuts"] == []


class TestStandardCoordinator:
    """Tests for ReefBeatStandardCoordinator."""

    async def test_fetches_light_device(
        self, hass: HomeAssistant, mock_client, light_device
    ):
        """Test that standard coordinator fetches light dashboard."""
        mock_client.get_light_dashboard = AsyncMock(
            return_value=LightDashboard(
                white_intensity=80,
                blue_intensity=60,
                moon_intensity=0,
                fan_speed=50,
                device_temp=35.0,
                acclimation_enabled=True,
                acclimation_pct=100,
            )
        )

        coordinator = ReefBeatStandardCoordinator(
            hass=hass,
            client=mock_client,
            aquarium_uid="aq-001",
            devices=[light_device],
        )

        data = await coordinator._async_update_data()

        assert "led-001" in data["lights"]
        assert data["lights"]["led-001"].white_intensity == 80

    async def test_fetches_pump_device(
        self, hass: HomeAssistant, mock_client, pump_device
    ):
        """Test that standard coordinator fetches pump dashboard."""
        mock_client.get_reef_run_dashboard = AsyncMock(
            return_value=ReefRunDashboard(pumps=())
        )

        coordinator = ReefBeatStandardCoordinator(
            hass=hass,
            client=mock_client,
            aquarium_uid="aq-001",
            devices=[pump_device],
        )

        data = await coordinator._async_update_data()

        assert "pump-001" in data["pumps"]

    async def test_fetches_wave_device(
        self, hass: HomeAssistant, mock_client, wave_device
    ):
        """Test that standard coordinator fetches wave status."""
        mock_client.get_reef_wave_status = AsyncMock(
            return_value=WaveStatus(
                program_name="Pulse",
                wave_type="pulse",
                forward_intensity=80,
                reverse_intensity=40,
                direction="forward",
            )
        )

        coordinator = ReefBeatStandardCoordinator(
            hass=hass,
            client=mock_client,
            aquarium_uid="aq-001",
            devices=[wave_device],
        )

        data = await coordinator._async_update_data()

        assert "wave-001" in data["waves"]

    async def test_fetches_mat_device(
        self, hass: HomeAssistant, mock_client, mat_device
    ):
        """Test that standard coordinator fetches mat config."""
        mock_client.get_reef_mat_config = AsyncMock(
            return_value=ReefMatConfig(
                rolls_remaining=3,
                daily_usage=1.5,
                hourly_usage=0.06,
            )
        )

        coordinator = ReefBeatStandardCoordinator(
            hass=hass,
            client=mock_client,
            aquarium_uid="aq-001",
            devices=[mat_device],
        )

        data = await coordinator._async_update_data()

        assert "mat-001" in data["mats"]

    async def test_fetches_dose_device(
        self, hass: HomeAssistant, mock_client, dose_device
    ):
        """Test that standard coordinator fetches dose dashboard."""
        mock_client.get_reef_dose_dashboard = AsyncMock(
            return_value=ReefDoseDashboard(is_active=False, battery_level="unknown", heads=())
        )

        coordinator = ReefBeatStandardCoordinator(
            hass=hass,
            client=mock_client,
            aquarium_uid="aq-001",
            devices=[dose_device],
        )

        data = await coordinator._async_update_data()

        assert "dose-001" in data["dosers"]

    async def test_fetches_multiple_device_types(
        self,
        hass: HomeAssistant,
        mock_client,
        light_device,
        pump_device,
        wave_device,
    ):
        """Test coordinator handles multiple device types in one update."""
        mock_client.get_light_dashboard = AsyncMock(
            return_value=LightDashboard(
                white_intensity=80,
                blue_intensity=60,
                moon_intensity=0,
                fan_speed=50,
                device_temp=35.0,
                acclimation_enabled=True,
                acclimation_pct=100,
            )
        )
        mock_client.get_reef_run_dashboard = AsyncMock(
            return_value=ReefRunDashboard(pumps=())
        )
        mock_client.get_reef_wave_status = AsyncMock(
            return_value=WaveStatus(
                program_name="Pulse",
                wave_type="pulse",
                forward_intensity=80,
                reverse_intensity=40,
                direction="forward",
            )
        )

        coordinator = ReefBeatStandardCoordinator(
            hass=hass,
            client=mock_client,
            aquarium_uid="aq-001",
            devices=[light_device, pump_device, wave_device],
        )

        data = await coordinator._async_update_data()

        assert "led-001" in data["lights"]
        assert "pump-001" in data["pumps"]
        assert "wave-001" in data["waves"]
        assert data["mats"] == {}
        assert data["dosers"] == {}

    async def test_auth_error_raises_config_entry_auth_failed(
        self, hass: HomeAssistant, mock_client, light_device
    ):
        """Test that ReefBeatAuthError is translated to ConfigEntryAuthFailed."""
        mock_client.get_light_dashboard = AsyncMock(
            side_effect=ReefBeatAuthError("expired")
        )

        coordinator = ReefBeatStandardCoordinator(
            hass=hass,
            client=mock_client,
            aquarium_uid="aq-001",
            devices=[light_device],
        )

        with pytest.raises(ConfigEntryAuthFailed):
            await coordinator._async_update_data()

    async def test_connection_error_raises_update_failed(
        self, hass: HomeAssistant, mock_client, light_device
    ):
        """Test that ReefBeatConnectionError is translated to UpdateFailed."""
        mock_client.get_light_dashboard = AsyncMock(
            side_effect=ReefBeatConnectionError("timeout")
        )

        coordinator = ReefBeatStandardCoordinator(
            hass=hass,
            client=mock_client,
            aquarium_uid="aq-001",
            devices=[light_device],
        )

        with pytest.raises(UpdateFailed):
            await coordinator._async_update_data()

    async def test_no_devices_returns_empty_dicts(
        self, hass: HomeAssistant, mock_client
    ):
        """Test coordinator with no devices returns all empty dicts."""
        coordinator = ReefBeatStandardCoordinator(
            hass=hass,
            client=mock_client,
            aquarium_uid="aq-001",
            devices=[],
        )

        data = await coordinator._async_update_data()

        assert data == {
            "lights": {},
            "pumps": {},
            "waves": {},
            "mats": {},
            "dosers": {},
        }
