# Home Assistant ReefBeat Integration Design

**Date:** 2026-03-05
**Status:** Approved
**Author:** Scott Gerlach + Claude

## Summary

A HACS custom integration for Home Assistant that exposes Red Sea ReefBeat devices as HA entities. Cloud-only (polling ReefBeat REST API), with architecture designed to support local device access in the future.

## Decisions

- **Distribution:** HACS custom integration
- **Communication:** Cloud API only (`cloud.reef-beat.com`), local access planned for future
- **Architecture:** Multi-coordinator with tiered polling (Approach B)
- **Scope:** All device types — ReefLED, ReefATO+, ReefRun, ReefWave, ReefMat, ReefDose
- **Controls:** Sensors + shortcuts + best-effort reverse-engineered write endpoints
- **Polling:** Tiered — 30s for critical (temp, leak), 60s for standard (lights, pumps, mat, notifications)

## ReefBeat API Overview

Based on [OpenReefBeat](https://github.com/MDamon/OpenReefBeat) reverse engineering docs.

**Authentication:** OAuth2 password grant. `POST /oauth/token` with email/password returns JWT access token (1hr TTL) + refresh token. Bearer auth on all subsequent requests.

**Key Endpoints:**
- `GET /aquarium` — list tanks
- `GET /aquarium/{uid}/dashboard` — consolidated device overview
- `GET /aquarium/{uid}/shortcut` — feed/maintenance/emergency states
- `GET /device` — all devices with config
- `GET /reef-ato/{hwid}/dashboard` — water temp, level, leak, pump, fills
- `GET /device/{hwid}/command/dashboard` — light intensities, color temp, fan, temp
- `GET /reef-run/{hwid}/dashboard` — pump intensity, state, temp per pump
- `GET /reef-wave/schedule/{hwid}` — wave program and intensities
- `GET /reef-mat/{hwid}/configuration` — roll usage
- `GET /notification/inapp` — notifications

**Limitations:** Only GET endpoints are documented. Write endpoints (control actions) require reverse engineering via mitmproxy.

## Project Structure

```
ha-reefbeat/
  custom_components/
    reefbeat/
      __init__.py              # Integration setup, coordinator creation
      manifest.json            # HACS metadata, dependencies
      config_flow.py           # UI-based setup (email/password)
      const.py                 # Constants (domains, defaults, API URLs)
      api/
        __init__.py
        client.py              # ReefBeat API client (auth, tokens, endpoints)
        models.py              # Frozen dataclasses for API responses
      coordinator.py           # Critical + Standard DataUpdateCoordinators
      entity.py                # Base ReefBeat entity class
      sensor.py                # Sensor entities
      binary_sensor.py         # Binary sensor entities
      switch.py                # Shortcut toggles
      button.py                # One-shot actions (future)
      diagnostics.py           # Debug info export (redacted)
      strings.json             # UI strings for config flow
      translations/
        en.json
  tests/                       # pytest suite
  hacs.json                    # HACS metadata
  README.md
  LICENSE
  .github/
    workflows/
      tests.yml                # CI: lint + test on PR
      hacs.yml                 # HACS validation action
```

## API Client (`api/client.py`)

`ReefBeatApiClient` class responsibilities:
- OAuth2 login and automatic token refresh
- Single `aiohttp.ClientSession` for connection pooling
- All device-specific GET endpoints
- Future POST/PUT endpoints for control

```python
class ReefBeatApiClient:
    BASE_URL = "https://cloud.reef-beat.com"

    async def authenticate(email, password) -> TokenPair
    async def refresh_token(refresh_token) -> TokenPair
    async def get_aquariums() -> list[Aquarium]
    async def get_dashboard(aquarium_uid) -> Dashboard
    async def get_devices() -> list[Device]
    async def get_ato_dashboard(hwid) -> AtoDashboard
    async def get_reef_run_dashboard(hwid) -> ReefRunDashboard
    async def get_light_dashboard(hwid) -> LightDashboard
    async def get_reef_wave_schedule(hwid) -> WaveSchedule
    async def get_reef_mat_config(hwid) -> ReefMatConfig
    async def get_reef_dose_dashboard(hwid) -> ReefDoseDashboard
    async def get_reef_dose_configuration(hwid) -> ReefDoseConfig
    async def get_shortcuts(aquarium_uid) -> list[Shortcut]
    async def get_notifications() -> list[Notification]
```

## Data Models (`api/models.py`)

Frozen dataclasses with `from_api_response` factory methods.

| Model | Key Fields |
|-------|-----------|
| `TokenPair` | access_token, refresh_token, expires_at |
| `Aquarium` | uid, name, model |
| `Device` | hwid, type, name, aquarium_uid |
| `AtoDashboard` | water_temp, water_level, leak_detected, pump_state, daily_fills, total_volume |
| `LightDashboard` | white_intensity, blue_intensity, moon_intensity, color_temp, fan_speed, device_temp, acclimation_pct |
| `ReefRunDashboard` | pumps[] (name, type, state, intensity, device_temp) |
| `WaveStatus` | program_name, type, forward_intensity, reverse_intensity, direction |
| `ReefMatConfig` | rolls_remaining, daily_usage, hourly_usage |
| `ReefDoseDashboard` | heads[] (supplement_name, daily_volume, total_volume, running, container_low, calibration_factor, next_dose_time) |
| `Shortcut` | type (feed/maintenance/emergency), active |
| `Notification` | type, message, timestamp, read |

## Coordinators (`coordinator.py`)

### CriticalDataCoordinator (30s)
- ATO dashboards (water temp, leak, water level) per device
- Shortcut states (emergency stop)

### StandardDataCoordinator (60s)
- Aquarium dashboard (consolidated overview)
- Light dashboards per device
- Pump dashboards per device
- Wave schedules per device
- Mat config per device
- Dose dashboards per device
- Notifications

## Entity Mapping

### Sensors (`sensor.py`)

| Device | Entity | Unit | Device Class | State Class |
|--------|--------|------|-------------|-------------|
| ATO | Water Temperature | C | `temperature` | `measurement` |
| ATO | Water Level | % | — | `measurement` |
| ATO | Daily Fill Count | fills | — | `total_increasing` |
| ATO | Total Volume Used | mL | `volume` | `total_increasing` |
| Light | White Intensity | % | — | `measurement` |
| Light | Blue Intensity | % | — | `measurement` |
| Light | Moon Intensity | % | — | `measurement` |
| Light | Color Temperature | K | — | `measurement` |
| Light | Fan Speed | % | — | `measurement` |
| Light | Device Temperature | C | `temperature` | `measurement` |
| Light | Acclimation Progress | % | — | `measurement` |
| Pump | Pump Intensity (per pump) | % | — | `measurement` |
| Pump | Device Temperature (per pump) | C | `temperature` | `measurement` |
| Wave | Forward Intensity | % | — | `measurement` |
| Wave | Reverse Intensity | % | — | `measurement` |
| Wave | Program Name | — | — | — |
| Mat | Rolls Remaining | rolls | — | `measurement` |
| Mat | Daily Roll Usage | rolls | — | `total_increasing` |
| Dose | Head N Supplement Name | — | — | — |
| Dose | Head N Daily Dose Volume | mL | `volume` | `total_increasing` |
| Dose | Head N Total Volume Dosed | mL | `volume` | `total_increasing` |
| Dose | Head N Calibration Factor | mL/s | — | `measurement` |
| Dose | Head N Next Dose Time | — | `timestamp` | — |
| Notifications | Unread Count | — | — | `measurement` |

### Binary Sensors (`binary_sensor.py`)

| Device | Entity | Device Class |
|--------|--------|-------------|
| ATO | Leak Detected | `moisture` |
| ATO | Pump Running | `running` |
| Pump | Pump Running (per pump) | `running` |
| Dose | Head N Running | `running` |
| Dose | Head N Container Low | `problem` |

### Switches (`switch.py`)

| Device | Entity | Notes |
|--------|--------|-------|
| Aquarium | Feed Mode | Toggle shortcut on/off |
| Aquarium | Maintenance Mode | Toggle shortcut on/off |
| Aquarium | Emergency Stop | Toggle shortcut on/off |

Switches degrade to read-only indicators if write endpoints are unavailable.

### Future Control Entities
- Dose Head N Enabled (switch)
- Dose Head N Dose Volume (number entity)
- Light intensity controls (number/light entity)
- Pump mode controls (select entity)

## Base Entity (`entity.py`)

All entities inherit from `CoordinatorEntity` + `ReefBeatEntity`:
- `device_info` — manufacturer: "Red Sea", model per device type, identifiers via hwid
- `unique_id` — `reefbeat_{hwid}_{sensor_key}`
- `available` — tied to coordinator health + device-specific data presence

## Integration Lifecycle

1. Config flow validates credentials via OAuth login
2. `async_setup_entry` creates API client, discovers aquariums + devices
3. Registers devices in HA device registry
4. Creates both coordinators, performs initial data fetch
5. Forwards to entity platforms (sensor, binary_sensor, switch)
6. Coordinators poll on their intervals, entities update automatically

## Error Handling

- API unreachable: `UpdateFailed` -> entities marked unavailable, retry next cycle
- Auth expired + refresh fails: `ConfigEntryAuthFailed` -> HA shows repair notification
- Individual device endpoint fails: that device's entities go unavailable, others unaffected

## HACS Configuration

**`manifest.json`:**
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

**`hacs.json`:**
```json
{
  "name": "ReefBeat",
  "render_readme": true,
  "homeassistant": "2024.1.0"
}
```

## Dev Environment

- Python 3.12+
- `pytest` + `pytest-homeassistant-custom-component`
- `aiohttp` (bundled with HA)
- HA dev container or local venv

## Future Work

- Local device communication (change `iot_class` to `local_polling`)
- Reverse-engineer write endpoints for device control
- Historical data sensors (temperature logs, ATO fill history)
- Energy dashboard integration (dosing volume tracking)
