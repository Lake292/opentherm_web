"""Constants for the OpenTherm Web integration."""
from __future__ import annotations

from datetime import timedelta
import logging

DOMAIN = "opentherm_web"
HOST = "host"
API_TOKEN = "api_token"
LEGACY_PASSWORD = "password"
LOGGER = logging.getLogger(__package__)
MANUFACTURER = "Pohorelice"
SCAN_INTERVAL = timedelta(seconds=30)
TIMEOUT = 5
