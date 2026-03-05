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
