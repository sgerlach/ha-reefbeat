"""Constants for the ReefBeat integration."""

from typing import Final

DOMAIN: Final = "reefbeat"

API_BASE_URL: Final = "https://cloud.thereefbeat.com"

CONF_EMAIL: Final = "email"
CONF_PASSWORD: Final = "password"

# Public OAuth client credentials extracted from the ReefBeat mobile app.
# These are shared across all app users (not user-specific secrets).
OAUTH_CLIENT_ID: Final = "gFjHtJpa"
OAUTH_CLIENT_SECRET: Final = "C9fogwrjDWORT2HY"

CRITICAL_SCAN_INTERVAL: Final = 30
STANDARD_SCAN_INTERVAL: Final = 60
