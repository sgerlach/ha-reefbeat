"""Tests for ReefBeat API client."""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from aiohttp import ClientResponseError

from custom_components.reefbeat.api.client import ReefBeatApiClient
from custom_components.reefbeat.api.models import TokenPair


@pytest.fixture
def mock_session():
    session = AsyncMock()
    return session


@pytest.fixture
def client(mock_session):
    return ReefBeatApiClient(session=mock_session)


class TestAuthenticate:
    async def test_successful_login(self, client, mock_session):
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value={
            "access_token": "jwt-token",
            "refresh_token": "refresh-token",
            "expires_in": 3600,
        })
        mock_session.post = AsyncMock(return_value=mock_response)

        token = await client.authenticate("user@example.com", "password123")

        assert token.access_token == "jwt-token"
        assert token.refresh_token == "refresh-token"
        mock_session.post.assert_called_once()
        call_kwargs = mock_session.post.call_args
        assert "/oauth/token" in str(call_kwargs)

    async def test_invalid_credentials(self, client, mock_session):
        mock_response = AsyncMock()
        mock_response.status = 401
        mock_response.raise_for_status = MagicMock(
            side_effect=ClientResponseError(
                request_info=MagicMock(), history=(), status=401
            )
        )
        mock_session.post = AsyncMock(return_value=mock_response)

        from custom_components.reefbeat.api.client import ReefBeatAuthError

        with pytest.raises(ReefBeatAuthError):
            await client.authenticate("bad@example.com", "wrong")


class TestTokenRefresh:
    async def test_successful_refresh(self, client, mock_session):
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value={
            "access_token": "new-jwt",
            "refresh_token": "new-refresh",
            "expires_in": 3600,
        })
        mock_session.post = AsyncMock(return_value=mock_response)

        token = await client.refresh_token("old-refresh-token")

        assert token.access_token == "new-jwt"


class TestAuthenticatedRequest:
    async def test_adds_bearer_header(self, client, mock_session):
        client._access_token = "my-token"
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value=[])
        mock_session.get = AsyncMock(return_value=mock_response)

        await client._request("GET", "/aquarium")

        call_kwargs = mock_session.get.call_args
        headers = call_kwargs.kwargs.get("headers", {})
        assert headers["Authorization"] == "Bearer my-token"


class TestGetAquariums:
    async def test_returns_aquarium_list(self, client, mock_session):
        client._access_token = "token"
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value=[
            {"uid": "aq-001", "name": "Reef Tank", "system_model": "REEFER XL 300"}
        ])
        mock_session.get = AsyncMock(return_value=mock_response)

        aquariums = await client.get_aquariums()

        assert len(aquariums) == 1
        assert aquariums[0].uid == "aq-001"


class TestGetDevices:
    async def test_returns_device_list(self, client, mock_session):
        client._access_token = "token"
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value=[
            {"hw_id": "hw-001", "type": "RSATO", "name": "ATO", "aquarium_uid": "aq-001"}
        ])
        mock_session.get = AsyncMock(return_value=mock_response)

        devices = await client.get_devices()

        assert len(devices) == 1
        assert devices[0].hwid == "hw-001"


class TestGetAtoDashboard:
    async def test_returns_ato_data(self, client, mock_session):
        client._access_token = "token"
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value={
            "ato_sensor": {"current_read": 26.2},
            "water_level": 85,
            "leak_sensor": {"leak_detected": False},
            "pump": {"state": "idle"},
            "daily_fill_count": 3,
            "total_volume": 450.5,
        })
        mock_session.get = AsyncMock(return_value=mock_response)

        ato = await client.get_ato_dashboard("hw-001")

        assert ato.water_temp == 26.2
        assert ato.leak_detected is False


class TestBaseUrl:
    async def test_uses_correct_base_url(self, client, mock_session):
        client._access_token = "token"
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value=[])
        mock_session.get = AsyncMock(return_value=mock_response)

        await client._request("GET", "/aquarium")

        call_args = mock_session.get.call_args
        assert "cloud.thereefbeat.com" in str(call_args)


class TestGetShortcuts:
    async def test_returns_shortcuts(self, client, mock_session):
        client._access_token = "token"
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value=[
            {"name": "Feed", "code": "feeding_1", "type": "feed", "enabled": False, "is_default": True},
            {"name": "Maintenance", "code": "maintenance_1", "type": "maintenance", "enabled": False, "is_default": True},
            {"name": "Emergency", "code": "emergency_1", "type": "emergency", "enabled": False, "is_default": True},
        ])
        mock_session.get = AsyncMock(return_value=mock_response)

        shortcuts = await client.get_shortcuts("aq-001")

        assert len(shortcuts) == 3
        assert shortcuts[0].shortcut_type.value == "feed"
        assert shortcuts[0].code == "feeding_1"
        assert shortcuts[0].enabled is False


class TestStartShortcut:
    async def test_posts_start(self, client, mock_session):
        client._access_token = "token"
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value={"success": True, "message": "feeding_1 successfully enabled"})
        mock_session.post = AsyncMock(return_value=mock_response)

        result = await client.start_shortcut("aq-001", "feeding_1")

        assert result["success"] is True
        call_args = mock_session.post.call_args
        assert "/aquarium/aq-001/shortcut/feeding_1/start" in str(call_args)


class TestStopShortcut:
    async def test_posts_stop(self, client, mock_session):
        client._access_token = "token"
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value={"success": True, "message": "feeding_1 successfully disabled"})
        mock_session.post = AsyncMock(return_value=mock_response)

        result = await client.stop_shortcut("aq-001", "feeding_1")

        assert result["success"] is True
        call_args = mock_session.post.call_args
        assert "/aquarium/aq-001/shortcut/feeding_1/stop" in str(call_args)


class TestTriggerManualDose:
    async def test_posts_manual_dose(self, client, mock_session):
        client._access_token = "token"
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value={
            "success": True,
            "message": "running manual dosing",
            "is_given_immediately": True,
        })
        mock_session.post = AsyncMock(return_value=mock_response)

        result = await client.trigger_manual_dose("dose-001", 1, 1.0)

        assert result["success"] is True
        call_args = mock_session.post.call_args
        assert "/reef-dosing/dose-001/head/1/manual" in str(call_args)
