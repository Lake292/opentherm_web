"""The OpenTherm Web integration."""
from __future__ import annotations

from typing import NamedTuple

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import API_TOKEN, DOMAIN, HOST, LEGACY_PASSWORD, LOGGER, SCAN_INTERVAL
from .opentherm_web_api import (
    OpenThermWebApi,
    OpenThermWebAuthError,
    OpenThermWebConnectionError,
)

PLATFORMS: list[Platform] = [
    Platform.CLIMATE,
    Platform.WATER_HEATER,
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up OpenTherm Web from a config entry."""

    coordinator = OpenThermWebCoordinator(hass, entry)
    try:
        await coordinator.web_api.authenticate()
    except OpenThermWebAuthError as err:
        raise ConfigEntryAuthFailed("Invalid authentication") from err
    except OpenThermWebConnectionError as err:
        raise ConfigEntryNotReady("Unable to connect") from err

    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    if unload_ok := await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        hass.data[DOMAIN].pop(entry.entry_id)

    return unload_ok


async def async_migrate_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Migrate config entry from older versions."""
    if entry.version < 2:
        data = {**entry.data}
        if LEGACY_PASSWORD in data and API_TOKEN not in data:
            data[API_TOKEN] = data.pop(LEGACY_PASSWORD)
        elif LEGACY_PASSWORD in data:
            del data[LEGACY_PASSWORD]

        unique_id = entry.unique_id or str(data.get(HOST, "")).rstrip("/").lower()
        hass.config_entries.async_update_entry(
            entry,
            data=data,
            unique_id=unique_id or entry.unique_id,
            version=2,
        )

    return True


class OpenThermWebData(NamedTuple):
    """Class for defining data in dict."""

    web_api: OpenThermWebApi


class OpenThermWebCoordinator(DataUpdateCoordinator[OpenThermWebData]):
    """Class to manage fetching OpenThermWeb data from single endpoint."""

    web_api: OpenThermWebApi

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
    ) -> None:
        """Initialize global OpenThermWeb data updater."""
        super().__init__(
            hass,
            LOGGER,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
            config_entry=entry,
        )

        self.web_api = OpenThermWebApi(
            async_get_clientsession(hass),
            entry.data[HOST],
            entry.data[API_TOKEN],
        )

    async def _async_update_data(self) -> OpenThermWebData:
        """Fetch data from OpenThermWeb."""
        try:
            await self.web_api.refresh_controller()
        except OpenThermWebAuthError as err:
            raise ConfigEntryAuthFailed("Invalid authentication") from err
        except OpenThermWebConnectionError as err:
            raise UpdateFailed(str(err)) from err

        return OpenThermWebData(web_api=self.web_api)
