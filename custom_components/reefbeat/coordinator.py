"""Data update coordinators for ReefBeat."""
from __future__ import annotations

import logging
from datetime import timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import (
    DataUpdateCoordinator,
    UpdateFailed,
)

from .api.client import ReefBeatApiClient, ReefBeatAuthError, ReefBeatConnectionError
from .api.models import Device, DeviceType
from .const import CRITICAL_SCAN_INTERVAL, DOMAIN, STANDARD_SCAN_INTERVAL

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
        """Initialize the critical coordinator."""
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
        """Fetch ATO dashboards and shortcuts."""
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
    """Coordinator for standard data: lights, pumps, waves, mat, dose."""

    def __init__(
        self,
        hass: HomeAssistant,
        client: ReefBeatApiClient,
        aquarium_uid: str,
        devices: list[Device],
    ) -> None:
        """Initialize the standard coordinator."""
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
        """Fetch dashboards for lights, pumps, waves, mats, and dosers."""
        try:
            lights: dict[str, Any] = {}
            pumps: dict[str, Any] = {}
            waves: dict[str, Any] = {}
            mats: dict[str, Any] = {}
            dosers: dict[str, Any] = {}

            for device in self._devices:
                match device.device_type:
                    case DeviceType.LIGHT:
                        lights[device.hwid] = (
                            await self._client.get_light_dashboard(device.hwid)
                        )
                    case DeviceType.PUMP:
                        pumps[device.hwid] = (
                            await self._client.get_reef_run_dashboard(device.hwid)
                        )
                    case DeviceType.WAVE:
                        waves[device.hwid] = (
                            await self._client.get_reef_wave_status(device.hwid)
                        )
                    case DeviceType.MAT:
                        mats[device.hwid] = (
                            await self._client.get_reef_mat_config(device.hwid)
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
