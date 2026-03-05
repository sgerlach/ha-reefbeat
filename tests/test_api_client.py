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
