"""Config flow for OpenTherm Web integration."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any
from urllib.parse import urlparse

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import API_TOKEN, DOMAIN, HOST, LOGGER
from .opentherm_web_api import (
    OpenThermWebApi,
    OpenThermWebAuthError,
    OpenThermWebConnectionError,
)

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(HOST): str,
        vol.Required(API_TOKEN): str,
    }
)

STEP_REAUTH_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(API_TOKEN): str,
    }
)


def _normalize_host(host: str) -> str:
    """Validate and normalize the host URL."""
    normalized = host.strip().rstrip("/")
    parsed = urlparse(normalized)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise InvalidHost
    return normalized


async def validate_input(hass: HomeAssistant, data: dict[str, Any]) -> dict[str, Any]:
    """Validate the user input allows us to connect."""
    host = _normalize_host(data[HOST])
    hub = OpenThermWebApi(
        async_get_clientsession(hass), host, data[API_TOKEN]
    )

    try:
        await hub.authenticate()
    except OpenThermWebAuthError as err:
        raise InvalidAuth from err
    except OpenThermWebConnectionError as err:
        raise CannotConnect from err

    return {"title": host, HOST: host}


class OpenThermWebConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for OpenTherm Web."""

    VERSION = 2

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                info = await validate_input(self.hass, user_input)
            except InvalidHost:
                errors["base"] = "invalid_host"
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except Exception:  # pylint: disable=broad-except
                LOGGER.exception("Unexpected exception")
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(info[HOST].lower())
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=info["title"],
                    data={HOST: info[HOST], API_TOKEN: user_input[API_TOKEN]},
                )

        return self.async_show_form(
            step_id="user", data_schema=STEP_USER_DATA_SCHEMA, errors=errors
        )

    async def async_step_reauth(
        self, entry_data: Mapping[str, Any]
    ) -> ConfigFlowResult:
        """Perform reauthentication upon an API authentication error."""
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm reauthentication dialog."""
        errors: dict[str, str] = {}
        reauth_entry = self._get_reauth_entry()

        if user_input is not None:
            data = {
                HOST: reauth_entry.data[HOST],
                API_TOKEN: user_input[API_TOKEN],
            }
            try:
                await validate_input(self.hass, data)
            except InvalidHost:
                errors["base"] = "invalid_host"
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except Exception:  # pylint: disable=broad-except
                LOGGER.exception("Unexpected exception")
                errors["base"] = "unknown"
            else:
                await self.async_set_unique_id(
                    reauth_entry.unique_id
                    or reauth_entry.data[HOST].rstrip("/").lower()
                )
                self._abort_if_unique_id_mismatch(reason="wrong_account")
                return self.async_update_reload_and_abort(
                    reauth_entry,
                    data_updates={API_TOKEN: user_input[API_TOKEN]},
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=STEP_REAUTH_DATA_SCHEMA,
            errors=errors,
        )


class CannotConnect(HomeAssistantError):
    """Error to indicate we cannot connect."""


class InvalidAuth(HomeAssistantError):
    """Error to indicate there is invalid auth."""


class InvalidHost(HomeAssistantError):
    """Error to indicate the host URL is invalid."""
