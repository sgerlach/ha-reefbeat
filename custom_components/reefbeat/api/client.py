"""ReefBeat cloud API client."""
from __future__ import annotations

import base64
from typing import Any

from aiohttp import ClientSession, ClientResponseError

from custom_components.reefbeat.const import (
    API_BASE_URL,
    OAUTH_CLIENT_ID,
    OAUTH_CLIENT_SECRET,
)


class ReefBeatError(Exception):
    """Base exception for ReefBeat API errors."""


class ReefBeatAuthError(ReefBeatError):
    """Authentication failed."""


class ReefBeatConnectionError(ReefBeatError):
    """Could not connect to ReefBeat API."""


class ReefBeatApiClient:
    """Client for the ReefBeat cloud REST API."""

    def __init__(self, session: ClientSession) -> None:
        self._session = session
        self._access_token: str | None = None
        self._refresh_token_value: str | None = None

    @property
    def authenticated(self) -> bool:
        """Return True if the client has a valid access token."""
        return self._access_token is not None

    async def authenticate(self, email: str, password: str) -> "TokenPair":
        """Authenticate with email and password via OAuth2 password grant."""
        from custom_components.reefbeat.api.models import TokenPair

        credentials = base64.b64encode(
            f"{OAUTH_CLIENT_ID}:{OAUTH_CLIENT_SECRET}".encode()
        ).decode()

        try:
            response = await self._session.post(
                f"{API_BASE_URL}/oauth/token",
                headers={
                    "Authorization": f"Basic {credentials}",
                    "Content-Type": "application/x-www-form-urlencoded",
                },
                data={
                    "grant_type": "password",
                    "username": email,
                    "password": password,
                },
            )
            if response.status == 401:
                raise ReefBeatAuthError("Invalid email or password")
            response.raise_for_status()
            data = await response.json()
        except ClientResponseError as err:
            if err.status == 401:
                raise ReefBeatAuthError(
                    "Invalid email or password"
                ) from err
            raise ReefBeatConnectionError(
                f"API request failed: {err.status}"
            ) from err

        token = TokenPair.from_api_response(data)
        self._access_token = token.access_token
        self._refresh_token_value = token.refresh_token
        return token

    async def refresh_token(self, refresh_token: str) -> "TokenPair":
        """Refresh the access token."""
        from custom_components.reefbeat.api.models import TokenPair

        credentials = base64.b64encode(
            f"{OAUTH_CLIENT_ID}:{OAUTH_CLIENT_SECRET}".encode()
        ).decode()

        try:
            response = await self._session.post(
                f"{API_BASE_URL}/oauth/token",
                headers={
                    "Authorization": f"Basic {credentials}",
                    "Content-Type": "application/x-www-form-urlencoded",
                },
                data={
                    "grant_type": "refresh_token",
                    "refresh_token": refresh_token,
                },
            )
            if response.status == 401:
                raise ReefBeatAuthError("Refresh token expired")
            response.raise_for_status()
            data = await response.json()
        except ClientResponseError as err:
            if err.status == 401:
                raise ReefBeatAuthError("Refresh token expired") from err
            raise ReefBeatConnectionError(
                f"API request failed: {err.status}"
            ) from err

        token = TokenPair.from_api_response(data)
        self._access_token = token.access_token
        self._refresh_token_value = token.refresh_token
        return token

    async def _request(self, method: str, path: str) -> Any:
        """Make an authenticated API request."""
        if not self._access_token:
            raise ReefBeatAuthError("Not authenticated")

        try:
            response = await getattr(self._session, method.lower())(
                f"{API_BASE_URL}{path}",
                headers={"Authorization": f"Bearer {self._access_token}"},
            )
            if response.status == 401:
                raise ReefBeatAuthError("Access token expired")
            response.raise_for_status()
            return await response.json()
        except ClientResponseError as err:
            if err.status == 401:
                raise ReefBeatAuthError("Access token expired") from err
            raise ReefBeatConnectionError(
                f"API request failed: {err.status}"
            ) from err

    async def _post_request(self, path: str, data: dict | None = None) -> Any:
        """Make an authenticated POST request."""
        if not self._access_token:
            raise ReefBeatAuthError("Not authenticated")

        try:
            kwargs: dict[str, Any] = {
                "headers": {"Authorization": f"Bearer {self._access_token}"},
            }
            if data is not None:
                kwargs["json"] = data
            response = await self._session.post(
                f"{API_BASE_URL}{path}",
                **kwargs,
            )
            if response.status == 401:
                raise ReefBeatAuthError("Access token expired")
            response.raise_for_status()
            return await response.json()
        except ClientResponseError as err:
            if err.status == 401:
                raise ReefBeatAuthError("Access token expired") from err
            raise ReefBeatConnectionError(
                f"API request failed: {err.status}"
            ) from err

    async def get_aquariums(self) -> list["Aquarium"]:
        """Get all aquariums for the authenticated user."""
        from custom_components.reefbeat.api.models import Aquarium

        data = await self._request("GET", "/aquarium")
        return [Aquarium.from_api_response(a) for a in data]

    async def get_devices(self) -> list["Device"]:
        """Get all devices."""
        from custom_components.reefbeat.api.models import Device

        data = await self._request("GET", "/device")
        return [Device.from_api_response(d) for d in data]

    async def get_ato_dashboard(self, hwid: str) -> "AtoDashboard":
        """Get ATO device dashboard."""
        from custom_components.reefbeat.api.models import AtoDashboard

        data = await self._request("GET", f"/reef-ato/{hwid}/dashboard")
        return AtoDashboard.from_api_response(data)

    async def get_light_dashboard(self, hwid: str) -> "LightDashboard":
        """Get ReefLED device dashboard (manual + acclimation)."""
        from custom_components.reefbeat.api.models import LightDashboard

        manual = await self._request("GET", f"/device/{hwid}/command/manual")
        acclimation = await self._request("GET", f"/device/{hwid}/command/acclimation")
        return LightDashboard.from_api_responses(manual=manual, acclimation=acclimation)

    async def get_reef_run_dashboard(self, hwid: str) -> "ReefRunDashboard":
        """Get ReefRun pump dashboard."""
        from custom_components.reefbeat.api.models import ReefRunDashboard

        data = await self._request("GET", f"/reef-run/{hwid}/dashboard")
        return ReefRunDashboard.from_api_response(data)

    async def get_reef_wave_status(self, hwid: str) -> "WaveStatus":
        """Get ReefWave status."""
        from custom_components.reefbeat.api.models import WaveStatus

        data = await self._request("GET", f"/reef-wave/schedule/{hwid}")
        return WaveStatus.from_api_response(data)

    async def get_reef_mat_config(self, hwid: str) -> "ReefMatConfig":
        """Get ReefMat configuration."""
        from custom_components.reefbeat.api.models import ReefMatConfig

        data = await self._request("GET", f"/reef-mat/{hwid}/configuration")
        return ReefMatConfig.from_api_response(data)

    async def get_reef_dose_dashboard(self, hwid: str) -> "ReefDoseDashboard":
        """Get ReefDose dashboard."""
        from custom_components.reefbeat.api.models import ReefDoseDashboard

        data = await self._request("GET", f"/reef-dosing/{hwid}/dashboard")
        return ReefDoseDashboard.from_api_response(data)

    async def get_shortcuts(self, aquarium_uid: str) -> list["Shortcut"]:
        """Get aquarium shortcuts (feed/maintenance/emergency)."""
        from custom_components.reefbeat.api.models import Shortcut

        data = await self._request("GET", f"/aquarium/{aquarium_uid}/shortcut")
        return [Shortcut.from_api_response(s) for s in data]

    async def start_shortcut(self, aquarium_uid: str, shortcut_code: str) -> dict:
        """Start an aquarium shortcut."""
        return await self._post_request(
            f"/aquarium/{aquarium_uid}/shortcut/{shortcut_code}/start"
        )

    async def stop_shortcut(self, aquarium_uid: str, shortcut_code: str) -> dict:
        """Stop an aquarium shortcut."""
        return await self._post_request(
            f"/aquarium/{aquarium_uid}/shortcut/{shortcut_code}/stop"
        )

    async def trigger_manual_dose(self, hwid: str, head_number: int, volume: float) -> dict:
        """Trigger a manual dose on a specific head."""
        return await self._post_request(
            f"/reef-dosing/{hwid}/head/{head_number}/manual",
            data={"volume": volume},
        )
