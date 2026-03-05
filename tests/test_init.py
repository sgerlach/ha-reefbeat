"""Tests for ReefBeat integration setup."""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from homeassistant.core import HomeAssistant

from custom_components.reefbeat.const import DOMAIN, CONF_EMAIL, CONF_PASSWORD


@pytest.fixture
def mock_config_entry(hass: HomeAssistant):
    """Return a mock config entry."""
    entry = MagicMock()
    entry.data = {CONF_EMAIL: "user@example.com", CONF_PASSWORD: "pass123"}
    entry.entry_id = "test_entry_id"
    entry.domain = DOMAIN
    entry.runtime_data = None
    entry.async_on_unload = MagicMock()
    return entry


@pytest.fixture
def mock_aquarium():
    """Return a mock aquarium."""
    aq = MagicMock()
    aq.uid = "aq-001"
    aq.name = "Tank"
    aq.model = "Reefer"
    return aq


async def test_setup_entry_success(
    hass: HomeAssistant, mock_config_entry, mock_aquarium
):
    """Test successful setup creates coordinators and forwards platforms."""
    with (
        patch(
            "custom_components.reefbeat.ReefBeatApiClient"
        ) as mock_client_cls,
        patch(
            "custom_components.reefbeat.async_get_clientsession"
        ) as mock_get_session,
        patch(
            "custom_components.reefbeat.ReefBeatCriticalCoordinator"
        ) as mock_critical_cls,
        patch(
            "custom_components.reefbeat.ReefBeatStandardCoordinator"
        ) as mock_standard_cls,
        patch.object(
            hass.config_entries,
            "async_forward_entry_setups",
            new_callable=AsyncMock,
        ) as mock_forward,
    ):
        mock_client = AsyncMock()
        mock_client.authenticate = AsyncMock()
        mock_client.get_aquariums = AsyncMock(return_value=[mock_aquarium])
        mock_client.get_devices = AsyncMock(return_value=[])
        mock_client_cls.return_value = mock_client

        mock_critical = AsyncMock()
        mock_critical.async_config_entry_first_refresh = AsyncMock()
        mock_critical_cls.return_value = mock_critical

        mock_standard = AsyncMock()
        mock_standard.async_config_entry_first_refresh = AsyncMock()
        mock_standard_cls.return_value = mock_standard

        from custom_components.reefbeat import async_setup_entry

        result = await async_setup_entry(hass, mock_config_entry)

        assert result is True
        mock_client.authenticate.assert_called_once_with(
            "user@example.com", "pass123"
        )
        mock_client.get_aquariums.assert_called_once()
        mock_client.get_devices.assert_called_once()
        mock_critical.async_config_entry_first_refresh.assert_called_once()
        mock_standard.async_config_entry_first_refresh.assert_called_once()
        mock_forward.assert_called_once()


async def test_setup_entry_stores_runtime_data(
    hass: HomeAssistant, mock_config_entry, mock_aquarium
):
    """Test that setup stores client, aquariums, devices, and coordinators."""
    with (
        patch(
            "custom_components.reefbeat.ReefBeatApiClient"
        ) as mock_client_cls,
        patch(
            "custom_components.reefbeat.async_get_clientsession"
        ),
        patch(
            "custom_components.reefbeat.ReefBeatCriticalCoordinator"
        ) as mock_critical_cls,
        patch(
            "custom_components.reefbeat.ReefBeatStandardCoordinator"
        ) as mock_standard_cls,
        patch.object(
            hass.config_entries,
            "async_forward_entry_setups",
            new_callable=AsyncMock,
        ),
    ):
        mock_client = AsyncMock()
        mock_client.get_aquariums = AsyncMock(return_value=[mock_aquarium])
        mock_client.get_devices = AsyncMock(return_value=[])
        mock_client_cls.return_value = mock_client

        mock_critical = AsyncMock()
        mock_critical.async_config_entry_first_refresh = AsyncMock()
        mock_critical_cls.return_value = mock_critical

        mock_standard = AsyncMock()
        mock_standard.async_config_entry_first_refresh = AsyncMock()
        mock_standard_cls.return_value = mock_standard

        from custom_components.reefbeat import async_setup_entry

        await async_setup_entry(hass, mock_config_entry)

        runtime = mock_config_entry.runtime_data
        assert runtime["client"] is mock_client
        assert runtime["aquariums"] == [mock_aquarium]
        assert runtime["devices"] == []
        assert runtime["critical_coordinator"] is mock_critical
        assert runtime["standard_coordinator"] is mock_standard


async def test_setup_entry_uses_first_aquarium_uid(
    hass: HomeAssistant, mock_config_entry, mock_aquarium
):
    """Test that setup passes first aquarium uid to coordinators."""
    with (
        patch(
            "custom_components.reefbeat.ReefBeatApiClient"
        ) as mock_client_cls,
        patch(
            "custom_components.reefbeat.async_get_clientsession"
        ),
        patch(
            "custom_components.reefbeat.ReefBeatCriticalCoordinator"
        ) as mock_critical_cls,
        patch(
            "custom_components.reefbeat.ReefBeatStandardCoordinator"
        ) as mock_standard_cls,
        patch.object(
            hass.config_entries,
            "async_forward_entry_setups",
            new_callable=AsyncMock,
        ),
    ):
        mock_client = AsyncMock()
        mock_client.get_aquariums = AsyncMock(return_value=[mock_aquarium])
        mock_client.get_devices = AsyncMock(return_value=[])
        mock_client_cls.return_value = mock_client

        mock_critical = AsyncMock()
        mock_critical.async_config_entry_first_refresh = AsyncMock()
        mock_critical_cls.return_value = mock_critical

        mock_standard = AsyncMock()
        mock_standard.async_config_entry_first_refresh = AsyncMock()
        mock_standard_cls.return_value = mock_standard

        from custom_components.reefbeat import async_setup_entry

        await async_setup_entry(hass, mock_config_entry)

        critical_call = mock_critical_cls.call_args
        assert critical_call.kwargs["aquarium_uid"] == "aq-001"
        standard_call = mock_standard_cls.call_args
        assert standard_call.kwargs["aquarium_uid"] == "aq-001"


async def test_setup_entry_no_aquariums_uses_empty_uid(
    hass: HomeAssistant, mock_config_entry
):
    """Test that setup handles no aquariums by using empty uid."""
    with (
        patch(
            "custom_components.reefbeat.ReefBeatApiClient"
        ) as mock_client_cls,
        patch(
            "custom_components.reefbeat.async_get_clientsession"
        ),
        patch(
            "custom_components.reefbeat.ReefBeatCriticalCoordinator"
        ) as mock_critical_cls,
        patch(
            "custom_components.reefbeat.ReefBeatStandardCoordinator"
        ) as mock_standard_cls,
        patch.object(
            hass.config_entries,
            "async_forward_entry_setups",
            new_callable=AsyncMock,
        ),
    ):
        mock_client = AsyncMock()
        mock_client.get_aquariums = AsyncMock(return_value=[])
        mock_client.get_devices = AsyncMock(return_value=[])
        mock_client_cls.return_value = mock_client

        mock_critical = AsyncMock()
        mock_critical.async_config_entry_first_refresh = AsyncMock()
        mock_critical_cls.return_value = mock_critical

        mock_standard = AsyncMock()
        mock_standard.async_config_entry_first_refresh = AsyncMock()
        mock_standard_cls.return_value = mock_standard

        from custom_components.reefbeat import async_setup_entry

        await async_setup_entry(hass, mock_config_entry)

        critical_call = mock_critical_cls.call_args
        assert critical_call.kwargs["aquarium_uid"] == ""


async def test_unload_entry(hass: HomeAssistant, mock_config_entry):
    """Test unloading a config entry."""
    with patch.object(
        hass.config_entries,
        "async_unload_platforms",
        new_callable=AsyncMock,
        return_value=True,
    ) as mock_unload:
        from custom_components.reefbeat import async_unload_entry

        result = await async_unload_entry(hass, mock_config_entry)

        assert result is True
        mock_unload.assert_called_once()
