# ReefBeat HA Integration Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a HACS custom integration that exposes all Red Sea ReefBeat devices as Home Assistant entities with tiered polling.

**Architecture:** Multi-coordinator cloud polling integration. An API client handles OAuth2 auth and all ReefBeat endpoints. Two DataUpdateCoordinators (critical 30s, standard 60s) distribute data to sensor, binary_sensor, and switch entity platforms.

**Tech Stack:** Python 3.12+, aiohttp, Home Assistant custom component APIs, pytest + pytest-homeassistant-custom-component

**Design doc:** `docs/plans/2026-03-05-ha-reefbeat-design.md`

---

## Phase 0: Project Scaffolding

### Task 1: Initialize project structure and dev dependencies

**Files:**
- Create: `custom_components/reefbeat/__init__.py` (empty for now)
- Create: `custom_components/reefbeat/manifest.json`
- Create: `custom_components/reefbeat/const.py`
- Create: `custom_components/reefbeat/api/__init__.py` (empty)
- Create: `hacs.json`
- Create: `requirements_test.txt`
- Create: `pyproject.toml`
- Create: `setup.cfg`
- Create: `.gitignore`

**Step 1: Create `.gitignore`**

```gitignore
__pycache__/
*.py[cod]
*.egg-info/
dist/
.eggs/
.venv/
venv/
.pytest_cache/
.coverage
htmlcov/
```

**Step 2: Create `pyproject.toml`**

```toml
[project]
name = "ha-reefbeat"
version = "0.1.0"
requires-python = ">=3.12"

[tool.pytest.ini_options]
testpaths = ["tests"]
asyncio_mode = "auto"
```

**Step 3: Create `requirements_test.txt`**

```
pytest==8.3.4
pytest-asyncio==0.24.0
pytest-homeassistant-custom-component==0.13.195
aiohttp
```

**Step 4: Create `hacs.json`**

```json
{
  "name": "ReefBeat",
  "render_readme": true,
  "homeassistant": "2024.1.0"
}
```

**Step 5: Create `custom_components/reefbeat/manifest.json`**

```json
{
  "domain": "reefbeat",
  "name": "Red Sea ReefBeat",
  "version": "0.1.0",
  "documentation": "https://github.com/sgerlach/ha-reefbeat",
  "issue_tracker": "https://github.com/sgerlach/ha-reefbeat/issues",
  "codeowners": ["@sgerlach"],
  "config_flow": true,
  "iot_class": "cloud_polling",
  "requirements": []
}
```

**Step 6: Create `custom_components/reefbeat/const.py`**

```python
"""Constants for the ReefBeat integration."""

from typing import Final

DOMAIN: Final = "reefbeat"

API_BASE_URL: Final = "https://cloud.reef-beat.com"

CONF_EMAIL: Final = "email"
CONF_PASSWORD: Final = "password"

CRITICAL_SCAN_INTERVAL: Final = 30
STANDARD_SCAN_INTERVAL: Final = 60
```

**Step 7: Create empty `__init__.py` files**

```python
# custom_components/reefbeat/__init__.py
"""Red Sea ReefBeat integration for Home Assistant."""

# custom_components/reefbeat/api/__init__.py
"""ReefBeat API client package."""
```

**Step 8: Create venv and install deps**

Run: `python3 -m venv .venv && source .venv/bin/activate && pip install -r requirements_test.txt`

**Step 9: Commit**

```bash
git add -A
git commit -m "chore: scaffold project structure and dev dependencies"
```

---

## Phase 1: API Client & Data Models

### Task 2: Data models

**Files:**
- Create: `custom_components/reefbeat/api/models.py`
- Create: `tests/test_models.py`

**Step 1: Write tests for model creation from API response dicts**

```python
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
        raw = {"uid": "aq-001", "name": "Reef Tank", "model": "Reefer 350"}
        aquarium = Aquarium.from_api_response(raw)
        assert aquarium.uid == "aq-001"
        assert aquarium.name == "Reef Tank"
        assert aquarium.model == "Reefer 350"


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
    def test_from_api_response(self):
        raw = {
            "white_intensity": 80,
            "blue_intensity": 60,
            "moon_intensity": 5,
            "color_temp": 14000,
            "fan_speed": 45,
            "temperature": 38.5,
            "acclimation": 75,
        }
        light = LightDashboard.from_api_response(raw)
        assert light.white_intensity == 80
        assert light.blue_intensity == 60
        assert light.moon_intensity == 5
        assert light.color_temp == 14000
        assert light.fan_speed == 45
        assert light.device_temp == 38.5
        assert light.acclimation_pct == 75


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
            "heads": [
                {
                    "head_number": 1,
                    "supplement_name": "Foundation A",
                    "daily_volume": 15.5,
                    "total_volume": 1200.0,
                    "running": False,
                    "container_low": False,
                    "calibration_factor": 1.05,
                    "next_dose_time": "2026-03-05T14:00:00Z",
                },
                {
                    "head_number": 2,
                    "supplement_name": "Foundation B",
                    "daily_volume": 12.0,
                    "total_volume": 980.0,
                    "running": True,
                    "container_low": False,
                    "calibration_factor": 1.02,
                    "next_dose_time": "2026-03-05T14:30:00Z",
                },
            ]
        }
        dose = ReefDoseDashboard.from_api_response(raw)
        assert len(dose.heads) == 2
        assert dose.heads[0].supplement_name == "Foundation A"
        assert dose.heads[1].running is True


class TestShortcut:
    def test_from_api_response(self):
        raw = {"type": "feed", "active": True}
        shortcut = Shortcut.from_api_response(raw)
        assert shortcut.shortcut_type == ShortcutType.FEED
        assert shortcut.active is True
```

**Step 2: Run tests to verify they fail**

Run: `cd /Users/scottgerlach/projects/ha-reefbeat && python -m pytest tests/test_models.py -v`
Expected: FAIL — modules don't exist yet

**Step 3: Implement models**

```python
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
    model: str

    @classmethod
    def from_api_response(cls, data: dict) -> Aquarium:
        return cls(
            uid=data["uid"],
            name=data.get("name", ""),
            model=data.get("model", ""),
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
            leak_detected=data.get("leak_sensor", {}).get("leak_detected", False),
            pump_state=data.get("pump", {}).get("state", "unknown"),
            daily_fills=data.get("daily_fill_count", 0),
            total_volume=data.get("total_volume", 0.0),
        )


@dataclass(frozen=True)
class LightDashboard:
    """ReefLED dashboard data."""

    white_intensity: int
    blue_intensity: int
    moon_intensity: int
    color_temp: int
    fan_speed: int
    device_temp: float
    acclimation_pct: int

    @classmethod
    def from_api_response(cls, data: dict) -> LightDashboard:
        return cls(
            white_intensity=data.get("white_intensity", 0),
            blue_intensity=data.get("blue_intensity", 0),
            moon_intensity=data.get("moon_intensity", 0),
            color_temp=data.get("color_temp", 0),
            fan_speed=data.get("fan_speed", 0),
            device_temp=data.get("temperature", 0.0),
            acclimation_pct=data.get("acclimation", 0),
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
            DoseHeadInfo.from_api_response(h)
            for h in data.get("heads", [])
        )
        return cls(heads=heads)


@dataclass(frozen=True)
class Shortcut:
    """Aquarium shortcut (feed/maintenance/emergency)."""

    shortcut_type: ShortcutType
    active: bool

    @classmethod
    def from_api_response(cls, data: dict) -> Shortcut:
        return cls(
            shortcut_type=ShortcutType(data.get("type", "unknown")),
            active=data.get("active", False),
        )
```

**Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_models.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add custom_components/reefbeat/api/models.py tests/test_models.py
git commit -m "feat: add ReefBeat API data models with factory methods"
```

---

### Task 3: API client — authentication

**Files:**
- Create: `custom_components/reefbeat/api/client.py`
- Create: `tests/test_api_client.py`

**Step 1: Write tests for authentication and token refresh**

```python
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
```

**Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_api_client.py -v`
Expected: FAIL — client module doesn't exist

**Step 3: Implement API client with auth**

```python
"""ReefBeat cloud API client."""
from __future__ import annotations

import base64
from typing import Any

from aiohttp import ClientSession, ClientResponseError


class ReefBeatError(Exception):
    """Base exception for ReefBeat API errors."""


class ReefBeatAuthError(ReefBeatError):
    """Authentication failed."""


class ReefBeatConnectionError(ReefBeatError):
    """Could not connect to ReefBeat API."""


# Client credentials from the ReefBeat app (shared/public OAuth client)
_CLIENT_ID = "reefbeat-app"
_CLIENT_SECRET = "reefbeat-app-secret"

_BASE_URL = "https://cloud.reef-beat.com"


class ReefBeatApiClient:
    """Client for the ReefBeat cloud REST API."""

    def __init__(self, session: ClientSession) -> None:
        self._session = session
        self._access_token: str | None = None
        self._refresh_token_value: str | None = None

    @property
    def authenticated(self) -> bool:
        return self._access_token is not None

    async def authenticate(self, email: str, password: str) -> "TokenPair":
        """Authenticate with email and password via OAuth2 password grant."""
        from custom_components.reefbeat.api.models import TokenPair

        credentials = base64.b64encode(
            f"{_CLIENT_ID}:{_CLIENT_SECRET}".encode()
        ).decode()

        try:
            response = await self._session.post(
                f"{_BASE_URL}/oauth/token",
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
                raise ReefBeatAuthError("Invalid email or password") from err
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
            f"{_CLIENT_ID}:{_CLIENT_SECRET}".encode()
        ).decode()

        try:
            response = await self._session.post(
                f"{_BASE_URL}/oauth/token",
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
                f"{_BASE_URL}{path}",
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
```

**Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_api_client.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add custom_components/reefbeat/api/client.py tests/test_api_client.py
git commit -m "feat: add ReefBeat API client with OAuth2 authentication"
```

---

### Task 4: API client — device endpoints

**Files:**
- Modify: `custom_components/reefbeat/api/client.py`
- Modify: `tests/test_api_client.py`

**Step 1: Write tests for device data endpoints**

Add to `tests/test_api_client.py`:

```python
class TestGetAquariums:
    async def test_returns_aquarium_list(self, client, mock_session):
        client._access_token = "token"
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value=[
            {"uid": "aq-001", "name": "Reef Tank", "model": "Reefer 350"}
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


class TestGetShortcuts:
    async def test_returns_shortcuts(self, client, mock_session):
        client._access_token = "token"
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.json = AsyncMock(return_value=[
            {"type": "feed", "active": False},
            {"type": "maintenance", "active": False},
            {"type": "emergency", "active": False},
        ])
        mock_session.get = AsyncMock(return_value=mock_response)

        shortcuts = await client.get_shortcuts("aq-001")

        assert len(shortcuts) == 3
        assert shortcuts[0].shortcut_type.value == "feed"
```

**Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_api_client.py -v -k "GetAquariums or GetDevices or GetAto or GetShortcuts"`
Expected: FAIL — methods don't exist

**Step 3: Add device endpoint methods to client**

Add to `ReefBeatApiClient` in `client.py`:

```python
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
        """Get ReefLED device dashboard."""
        from custom_components.reefbeat.api.models import LightDashboard

        data = await self._request("GET", f"/device/{hwid}/command/dashboard")
        return LightDashboard.from_api_response(data)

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
```

**Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_api_client.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add custom_components/reefbeat/api/client.py tests/test_api_client.py
git commit -m "feat: add device data endpoint methods to API client"
```

---

## Phase 2: Config Flow

### Task 5: Config flow with credential validation

**Files:**
- Create: `custom_components/reefbeat/config_flow.py`
- Create: `custom_components/reefbeat/strings.json`
- Create: `custom_components/reefbeat/translations/en.json`
- Create: `tests/test_config_flow.py`

**Step 1: Write tests for config flow**

```python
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
```

**Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_config_flow.py -v`
Expected: FAIL

**Step 3: Implement config flow**

`custom_components/reefbeat/config_flow.py`:

```python
"""Config flow for ReefBeat integration."""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api.client import ReefBeatApiClient, ReefBeatAuthError, ReefBeatConnectionError
from .const import DOMAIN, CONF_EMAIL, CONF_PASSWORD

_LOGGER = logging.getLogger(__name__)

USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_EMAIL): str,
        vol.Required(CONF_PASSWORD): str,
    }
)


class ReefBeatConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for ReefBeat."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            session = async_get_clientsession(self.hass)
            client = ReefBeatApiClient(session=session)

            try:
                await client.authenticate(
                    user_input[CONF_EMAIL], user_input[CONF_PASSWORD]
                )
            except ReefBeatAuthError:
                errors["base"] = "invalid_auth"
            except ReefBeatConnectionError:
                errors["base"] = "cannot_connect"
            except Exception:
                _LOGGER.exception("Unexpected error during ReefBeat login")
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(user_input[CONF_EMAIL])
                self._abort_if_unique_id_configured()

                return self.async_create_entry(
                    title=user_input[CONF_EMAIL],
                    data=user_input,
                )

        return self.async_show_form(
            step_id="user",
            data_schema=USER_SCHEMA,
            errors=errors,
        )
```

`custom_components/reefbeat/strings.json`:

```json
{
  "config": {
    "step": {
      "user": {
        "title": "Red Sea ReefBeat",
        "description": "Enter your ReefBeat account credentials.",
        "data": {
          "email": "Email",
          "password": "Password"
        }
      }
    },
    "error": {
      "invalid_auth": "Invalid email or password.",
      "cannot_connect": "Could not connect to ReefBeat cloud.",
      "unknown": "An unexpected error occurred."
    },
    "abort": {
      "already_configured": "This account is already configured."
    }
  }
}
```

`custom_components/reefbeat/translations/en.json`: (same content as strings.json)

**Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_config_flow.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add custom_components/reefbeat/config_flow.py custom_components/reefbeat/strings.json custom_components/reefbeat/translations/en.json tests/test_config_flow.py
git commit -m "feat: add config flow with OAuth2 credential validation"
```

---

## Phase 3: Coordinators

### Task 6: DataUpdateCoordinators

**Files:**
- Create: `custom_components/reefbeat/coordinator.py`
- Create: `tests/test_coordinator.py`

**Step 1: Write tests for both coordinators**

```python
"""Tests for ReefBeat data update coordinators."""
import pytest
from unittest.mock import AsyncMock, MagicMock
from datetime import timedelta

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
    Shortcut,
    ShortcutType,
    Device,
    DeviceType,
)


@pytest.fixture
def mock_client():
    client = AsyncMock()
    return client


@pytest.fixture
def ato_device():
    return Device(hwid="ato-001", device_type=DeviceType.ATO, name="ATO", aquarium_uid="aq-001")


class TestCriticalCoordinator:
    async def test_fetches_ato_and_shortcuts(self, hass: HomeAssistant, mock_client, ato_device):
        mock_client.get_ato_dashboard = AsyncMock(
            return_value=AtoDashboard(
                water_temp=26.5, water_level=90, leak_detected=False,
                pump_state="idle", daily_fills=2, total_volume=300.0,
            )
        )
        mock_client.get_shortcuts = AsyncMock(
            return_value=[Shortcut(shortcut_type=ShortcutType.FEED, active=False)]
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

    async def test_auth_error_raises_config_entry_auth_failed(
        self, hass: HomeAssistant, mock_client, ato_device
    ):
        mock_client.get_ato_dashboard = AsyncMock(side_effect=ReefBeatAuthError("expired"))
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
```

**Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_coordinator.py -v`
Expected: FAIL

**Step 3: Implement coordinators**

```python
"""Data update coordinators for ReefBeat."""
from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api.client import ReefBeatApiClient, ReefBeatAuthError, ReefBeatConnectionError
from .api.models import Device, DeviceType
from .const import DOMAIN, CRITICAL_SCAN_INTERVAL, STANDARD_SCAN_INTERVAL

_LOGGER = logging.getLogger(__name__)


class ReefBeatCriticalCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator for critical data: ATO (temp, leak) and shortcuts."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: ReefBeatApiClient,
        aquarium_uid: str,
        devices: list[Device],
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_critical",
            update_interval=timedelta(seconds=CRITICAL_SCAN_INTERVAL),
        )
        self._client = client
        self._aquarium_uid = aquarium_uid
        self._ato_devices = [d for d in devices if d.device_type == DeviceType.ATO]

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            ato_data: dict[str, Any] = {}
            for device in self._ato_devices:
                ato_data[device.hwid] = await self._client.get_ato_dashboard(
                    device.hwid
                )

            shortcuts = await self._client.get_shortcuts(self._aquarium_uid)

            return {"ato": ato_data, "shortcuts": shortcuts}

        except ReefBeatAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except ReefBeatConnectionError as err:
            raise UpdateFailed(str(err)) from err


class ReefBeatStandardCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator for standard data: lights, pumps, waves, mat, dose, notifications."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: ReefBeatApiClient,
        aquarium_uid: str,
        devices: list[Device],
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_standard",
            update_interval=timedelta(seconds=STANDARD_SCAN_INTERVAL),
        )
        self._client = client
        self._aquarium_uid = aquarium_uid
        self._devices = devices

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            lights: dict[str, Any] = {}
            pumps: dict[str, Any] = {}
            waves: dict[str, Any] = {}
            mats: dict[str, Any] = {}
            dosers: dict[str, Any] = {}

            for device in self._devices:
                match device.device_type:
                    case DeviceType.LIGHT:
                        lights[device.hwid] = await self._client.get_light_dashboard(
                            device.hwid
                        )
                    case DeviceType.PUMP:
                        pumps[device.hwid] = await self._client.get_reef_run_dashboard(
                            device.hwid
                        )
                    case DeviceType.WAVE:
                        waves[device.hwid] = await self._client.get_reef_wave_status(
                            device.hwid
                        )
                    case DeviceType.MAT:
                        mats[device.hwid] = await self._client.get_reef_mat_config(
                            device.hwid
                        )
                    case DeviceType.DOSE:
                        dosers[device.hwid] = (
                            await self._client.get_reef_dose_dashboard(device.hwid)
                        )

            return {
                "lights": lights,
                "pumps": pumps,
                "waves": waves,
                "mats": mats,
                "dosers": dosers,
            }

        except ReefBeatAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except ReefBeatConnectionError as err:
            raise UpdateFailed(str(err)) from err
```

**Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_coordinator.py -v`
Expected: All PASS

**Step 5: Commit**

```bash
git add custom_components/reefbeat/coordinator.py tests/test_coordinator.py
git commit -m "feat: add critical and standard data update coordinators"
```

---

## Phase 4: Integration Setup & Base Entity

### Task 7: Integration `__init__.py` setup

**Files:**
- Modify: `custom_components/reefbeat/__init__.py`
- Create: `tests/test_init.py`

**Step 1: Write tests for integration setup**

```python
"""Tests for ReefBeat integration setup."""
import pytest
from unittest.mock import AsyncMock, patch, MagicMock

from homeassistant.core import HomeAssistant
from homeassistant.config_entries import ConfigEntryState

from custom_components.reefbeat.const import DOMAIN


@pytest.fixture
def mock_config_entry(hass: HomeAssistant):
    entry = MagicMock()
    entry.data = {"email": "user@example.com", "password": "pass123"}
    entry.entry_id = "test_entry_id"
    entry.domain = DOMAIN
    entry.runtime_data = None
    entry.async_on_unload = MagicMock()
    return entry


async def test_setup_entry_success(hass: HomeAssistant, mock_config_entry):
    """Test successful setup creates coordinators and forwards platforms."""
    with (
        patch(
            "custom_components.reefbeat.ReefBeatApiClient"
        ) as mock_client_cls,
        patch(
            "custom_components.reefbeat.async_forward_entry_setups",
            new_callable=AsyncMock,
        ) as mock_forward,
    ):
        mock_client = AsyncMock()
        mock_client.authenticate = AsyncMock()
        mock_client.get_aquariums = AsyncMock(
            return_value=[MagicMock(uid="aq-001", name="Tank", model="Reefer")]
        )
        mock_client.get_devices = AsyncMock(return_value=[])
        mock_client_cls.return_value = mock_client

        from custom_components.reefbeat import async_setup_entry

        result = await async_setup_entry(hass, mock_config_entry)

        assert result is True
        mock_client.authenticate.assert_called_once_with(
            "user@example.com", "pass123"
        )
```

**Step 2: Run test to verify it fails**

Run: `python -m pytest tests/test_init.py -v`
Expected: FAIL

**Step 3: Implement `__init__.py`**

```python
"""Red Sea ReefBeat integration for Home Assistant."""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api.client import ReefBeatApiClient
from .const import DOMAIN, CONF_EMAIL, CONF_PASSWORD
from .coordinator import ReefBeatCriticalCoordinator, ReefBeatStandardCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.SWITCH,
]

type ReefBeatConfigEntry = ConfigEntry


async def async_setup_entry(hass: HomeAssistant, entry: ReefBeatConfigEntry) -> bool:
    """Set up ReefBeat from a config entry."""
    session = async_get_clientsession(hass)
    client = ReefBeatApiClient(session=session)

    await client.authenticate(entry.data[CONF_EMAIL], entry.data[CONF_PASSWORD])

    aquariums = await client.get_aquariums()
    devices = await client.get_devices()

    aquarium_uid = aquariums[0].uid if aquariums else ""

    critical_coordinator = ReefBeatCriticalCoordinator(
        hass=hass,
        client=client,
        aquarium_uid=aquarium_uid,
        devices=devices,
    )
    standard_coordinator = ReefBeatStandardCoordinator(
        hass=hass,
        client=client,
        aquarium_uid=aquarium_uid,
        devices=devices,
    )

    await critical_coordinator.async_config_entry_first_refresh()
    await standard_coordinator.async_config_entry_first_refresh()

    entry.runtime_data = {
        "client": client,
        "aquariums": aquariums,
        "devices": devices,
        "critical_coordinator": critical_coordinator,
        "standard_coordinator": standard_coordinator,
    }

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ReefBeatConfigEntry) -> bool:
    """Unload a ReefBeat config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
```

**Step 4: Run tests to verify they pass**

Run: `python -m pytest tests/test_init.py -v`
Expected: PASS

**Step 5: Commit**

```bash
git add custom_components/reefbeat/__init__.py tests/test_init.py
git commit -m "feat: add integration setup with device discovery and coordinator creation"
```

---

### Task 8: Base entity class

**Files:**
- Create: `custom_components/reefbeat/entity.py`

**Step 1: Implement base entity**

```python
"""Base entity for ReefBeat integration."""
from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity, DataUpdateCoordinator

from .api.models import Device, DeviceType
from .const import DOMAIN

DEVICE_TYPE_MODELS: dict[DeviceType, str] = {
    DeviceType.ATO: "ReefATO+",
    DeviceType.LIGHT: "ReefLED",
    DeviceType.PUMP: "ReefRun",
    DeviceType.WAVE: "ReefWave",
    DeviceType.MAT: "ReefMat",
    DeviceType.DOSE: "ReefDose",
}


class ReefBeatEntity(CoordinatorEntity):
    """Base class for ReefBeat entities."""

    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: DataUpdateCoordinator,
        device: Device,
        key: str,
    ) -> None:
        super().__init__(coordinator)
        self._device = device
        self._key = key
        self._attr_unique_id = f"reefbeat_{device.hwid}_{key}"

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self._device.hwid)},
            name=self._device.name,
            manufacturer="Red Sea",
            model=DEVICE_TYPE_MODELS.get(self._device.device_type, "Unknown"),
        )
```

**Step 2: Commit**

```bash
git add custom_components/reefbeat/entity.py
git commit -m "feat: add base ReefBeat entity class with device info"
```

---

## Phase 5: Entity Platforms

### Task 9: Sensor entities

**Files:**
- Create: `custom_components/reefbeat/sensor.py`
- Create: `tests/test_sensor.py`

**Step 1: Write tests for sensor entity creation**

Test that `async_setup_entry` creates the expected sensor entities for each device type. Test that sensor values are read correctly from coordinator data. Focus on ATO water temp and light white intensity as representative examples.

**Step 2: Run tests to verify they fail**

Run: `python -m pytest tests/test_sensor.py -v`

**Step 3: Implement sensor platform**

Create sensor entity descriptions for each device type using `SensorEntityDescription`. Implement `async_setup_entry` that iterates devices from `entry.runtime_data` and creates appropriate sensor entities. Each sensor reads its value from the coordinator's data dict using device hwid + sensor key.

Cover all sensors from the design doc entity mapping table: ATO (4 sensors), Light (7), Pump (2 per pump), Wave (3), Mat (2), Dose (5 per head), Notifications (1).

**Step 4: Run tests to verify they pass**

**Step 5: Commit**

```bash
git commit -m "feat: add sensor entities for all ReefBeat device types"
```

---

### Task 10: Binary sensor entities

**Files:**
- Create: `custom_components/reefbeat/binary_sensor.py`
- Create: `tests/test_binary_sensor.py`

**Step 1: Write tests for binary sensor creation**

Test ATO leak detection, ATO pump running, ReefRun pump running, Dose head running, Dose container low.

**Step 2: Run tests to verify they fail**

**Step 3: Implement binary sensor platform**

Cover: ATO leak (moisture), ATO pump running, Pump running (per pump), Dose head running, Dose container low (problem).

**Step 4: Run tests to verify they pass**

**Step 5: Commit**

```bash
git commit -m "feat: add binary sensor entities for leak, pump, and dose status"
```

---

### Task 11: Switch entities for shortcuts

**Files:**
- Create: `custom_components/reefbeat/switch.py`
- Create: `tests/test_switch.py`

**Step 1: Write tests for switch entities**

Test that switches read shortcut state from critical coordinator. Test that `async_turn_on` / `async_turn_off` log warnings when write endpoints are unavailable (initial implementation). Test graceful degradation.

**Step 2: Run tests to verify they fail**

**Step 3: Implement switch platform**

Three switches: Feed Mode, Maintenance Mode, Emergency Stop. Read state from critical coordinator's shortcuts data. `async_turn_on` / `async_turn_off` log a warning and call `async_request_refresh()` — actual write endpoints to be added when reverse-engineered.

**Step 4: Run tests to verify they pass**

**Step 5: Commit**

```bash
git commit -m "feat: add switch entities for aquarium shortcuts (read-only initial)"
```

---

## Phase 6: Diagnostics & Packaging

### Task 12: Diagnostics

**Files:**
- Create: `custom_components/reefbeat/diagnostics.py`

**Step 1: Implement diagnostics**

```python
"""Diagnostics for ReefBeat integration."""
from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

TO_REDACT = {"email", "password", "access_token", "refresh_token"}


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    runtime = entry.runtime_data

    return async_redact_data(
        {
            "config_entry": entry.as_dict(),
            "aquariums": [
                {"uid": a.uid, "name": a.name, "model": a.model}
                for a in runtime["aquariums"]
            ],
            "devices": [
                {
                    "hwid": d.hwid,
                    "type": d.device_type.value,
                    "name": d.name,
                }
                for d in runtime["devices"]
            ],
            "critical_data": runtime["critical_coordinator"].data,
            "standard_data": runtime["standard_coordinator"].data,
        },
        TO_REDACT,
    )
```

**Step 2: Commit**

```bash
git commit -m "feat: add diagnostics with credential redaction"
```

---

### Task 13: CI workflows

**Files:**
- Create: `.github/workflows/tests.yml`
- Create: `.github/workflows/hacs.yml`

**Step 1: Create test workflow**

```yaml
# .github/workflows/tests.yml
name: Tests
on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install -r requirements_test.txt
      - run: python -m pytest tests/ -v --tb=short
```

**Step 2: Create HACS validation workflow**

```yaml
# .github/workflows/hacs.yml
name: HACS Validation
on:
  push:
    branches: [main]
  pull_request:
    branches: [main]
jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: hacs/action@main
        with:
          category: integration
```

**Step 3: Commit**

```bash
git add .github/
git commit -m "ci: add test and HACS validation workflows"
```

---

### Task 14: README and final packaging

**Files:**
- Create: `README.md`
- Create: `LICENSE`

**Step 1: Write README**

Cover: what it does, supported devices, installation via HACS, configuration steps, available entities, known limitations (read-only shortcuts, undocumented dose endpoints).

**Step 2: Add MIT license**

**Step 3: Final commit**

```bash
git add README.md LICENSE
git commit -m "docs: add README with install instructions and MIT license"
```

---

## Phase 7: API Reverse Engineering (Manual)

### Task 15: Capture ReefDose and write endpoints via mitmproxy

This is a manual task requiring physical access to the ReefBeat iOS/Android app.

**Steps:**
1. Set up mitmproxy on your machine
2. Configure phone to use mitmproxy as proxy
3. Install mitmproxy CA cert on phone
4. Open ReefBeat app, navigate through all device screens
5. Capture ReefDose dashboard/config endpoints
6. Trigger shortcut toggles (feed, maintenance, emergency) — capture POST/PUT
7. Change light intensity, pump modes — capture write endpoints
8. Document all discovered endpoints in `docs/api-endpoints.md`
9. Update `api/client.py` and `api/models.py` with actual response shapes
10. Update switch entities to use real write endpoints

---

## Summary

| Phase | Tasks | What's Built |
|-------|-------|-------------|
| 0 | 1 | Project scaffolding, deps |
| 1 | 2-4 | API client + data models |
| 2 | 5 | Config flow |
| 3 | 6 | Coordinators |
| 4 | 7-8 | Integration setup + base entity |
| 5 | 9-11 | Sensor, binary sensor, switch platforms |
| 6 | 12-14 | Diagnostics, CI, README |
| 7 | 15 | Manual API reverse engineering |

After Phase 6 you have a working, installable HACS integration with read-only sensors for all documented devices. Phase 7 unlocks controls and ReefDose.
