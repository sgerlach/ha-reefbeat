"""Tests for ReefBeat config flow."""
import pytest
from unittest.mock import AsyncMock, patch

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.reefbeat.const import DOMAIN


async def test_user_form_shown(hass: HomeAssistant):
    """Test that the user form is shown on init."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "user"


async def test_successful_login_creates_entry(hass: HomeAssistant):
    """Test successful login creates a config entry."""
    with patch(
        "custom_components.reefbeat.config_flow.ReefBeatApiClient"
    ) as mock_client_cls:
        mock_client = AsyncMock()
        mock_client.authenticate = AsyncMock()
        mock_client.get_aquariums = AsyncMock(return_value=[])
        mock_client_cls.return_value = mock_client

        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            user_input={"email": "user@example.com", "password": "pass123"},
        )

        assert result["type"] is FlowResultType.CREATE_ENTRY
        assert result["title"] == "user@example.com"
        assert result["data"]["email"] == "user@example.com"
        assert result["data"]["password"] == "pass123"


async def test_invalid_credentials_shows_error(hass: HomeAssistant):
    """Test invalid credentials show an error."""
    with patch(
        "custom_components.reefbeat.config_flow.ReefBeatApiClient"
    ) as mock_client_cls:
        from custom_components.reefbeat.api.client import ReefBeatAuthError

        mock_client = AsyncMock()
        mock_client.authenticate = AsyncMock(side_effect=ReefBeatAuthError("Bad creds"))
        mock_client_cls.return_value = mock_client

        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            user_input={"email": "bad@example.com", "password": "wrong"},
        )

        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "invalid_auth"}


async def test_connection_error_shows_error(hass: HomeAssistant):
    """Test connection error shows cannot_connect."""
    with patch(
        "custom_components.reefbeat.config_flow.ReefBeatApiClient"
    ) as mock_client_cls:
        from custom_components.reefbeat.api.client import ReefBeatConnectionError

        mock_client = AsyncMock()
        mock_client.authenticate = AsyncMock(
            side_effect=ReefBeatConnectionError("Timeout")
        )
        mock_client_cls.return_value = mock_client

        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            user_input={"email": "user@example.com", "password": "pass"},
        )

        assert result["type"] is FlowResultType.FORM
        assert result["errors"] == {"base": "cannot_connect"}
