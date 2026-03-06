"""Red Sea ReefBeat integration for Home Assistant."""
from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .api.client import ReefBeatApiClient
from .const import CONF_EMAIL, CONF_PASSWORD
from .coordinator import ReefBeatCriticalCoordinator, ReefBeatStandardCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.SWITCH,
    Platform.BUTTON,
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
