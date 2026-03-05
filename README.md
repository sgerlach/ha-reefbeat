# Red Sea ReefBeat for Home Assistant

A custom [Home Assistant](https://www.home-assistant.io/) integration for
[Red Sea ReefBeat](https://www.redseafish.com/reefbeat/) aquarium devices.
It polls the ReefBeat cloud API and exposes your devices as Home Assistant
entities so you can monitor water parameters, lighting, dosing schedules,
and more from a single dashboard.

## Supported Devices

| Device | Type |
|---|---|
| ReefATO+ | Auto top-off |
| ReefLED | LED lighting |
| ReefRun | Return/circulation pumps |
| ReefWave | Wave pumps |
| ReefMat | Filter mat roller |
| ReefDose | Dosing pump |

## Installation

### HACS (recommended)

1. Open **HACS** in Home Assistant.
2. Select **Integrations**, then click the three-dot menu and choose
   **Custom repositories**.
3. Add the repository URL `https://github.com/sgerlach/ha-reefbeat` with
   category **Integration**.
4. Search for **ReefBeat** in HACS and install it.
5. Restart Home Assistant.

### Manual

1. Copy the `custom_components/reefbeat` directory into your Home Assistant
   `config/custom_components/` directory.
2. Restart Home Assistant.

## Configuration

1. Go to **Settings > Devices & Services > Add Integration**.
2. Search for **Red Sea ReefBeat**.
3. Enter the email and password you use for the ReefBeat mobile app.
4. The integration will discover your aquariums and all connected devices
   automatically.

## Available Entities

### Sensors

**ReefATO+**

- Water temperature
- Water level (%)
- Daily fill count
- Total volume used

**ReefLED**

- White intensity (%)
- Blue intensity (%)
- Moon intensity (%)
- Color temperature (K)
- Fan speed (%)
- Device temperature
- Acclimation progress (%)

**ReefRun** (per pump)

- Pump intensity (%)
- Pump device temperature

**ReefWave**

- Forward intensity (%)
- Reverse intensity (%)
- Wave program name

**ReefMat**

- Rolls remaining
- Daily roll usage

**ReefDose** (per dosing head)

- Supplement name
- Daily dose volume (mL)
- Total volume dosed (mL)
- Calibration factor (mL/s)
- Next dose time

### Binary Sensors

**ReefATO+**

- Leak detected
- Pump running

**ReefRun** (per pump)

- Pump running

**ReefDose** (per dosing head)

- Head running
- Container low

### Switches (per aquarium)

- Feed Mode
- Maintenance Mode
- Emergency Stop

> **Note:** Switches currently reflect the state reported by the cloud API
> but toggling them has no effect. The write endpoints have not yet been
> reverse-engineered. Attempts to turn a switch on or off will log a warning
> and refresh the current state.

## Polling Intervals

| Category | Interval | Devices |
|---|---|---|
| Critical | 30 seconds | ReefATO+ (leak, water level) |
| Standard | 60 seconds | All other devices |

## Known Limitations

- **Switches are read-only.** The ReefBeat cloud write endpoints for
  shortcuts (feed, maintenance, emergency) have not been reverse-engineered
  yet. Toggling a switch logs a warning and refreshes state only.
- **Cloud-only.** The integration communicates exclusively with the ReefBeat
  cloud API. There is no local/LAN device communication at this time.
- **ReefDose data is approximate.** The ReefDose API endpoints were mapped
  from limited reverse engineering and may be incomplete or inaccurate.
- **Single aquarium.** Shortcut switches are created for the first aquarium
  returned by the API. Multi-aquarium setups have not been tested.

## Credits

This integration is based on the
[OpenReefBeat](https://github.com/divingpixel/OpenReefBeat) reverse
engineering work that documented the ReefBeat cloud API endpoints and data
structures.

## License

This project is licensed under the [MIT License](LICENSE).
