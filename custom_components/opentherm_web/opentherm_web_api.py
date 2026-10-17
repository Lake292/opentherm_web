"""WebApi Poller for OpenThermWeb."""
from __future__ import annotations

from typing import Any

import aiohttp

from .const import TIMEOUT
from .opentherm_controller import OpenThermController


class OpenThermWebApiError(Exception):
    """Base exception for OpenTherm Web API errors."""


class OpenThermWebAuthError(OpenThermWebApiError):
    """Raised when authentication fails."""


class OpenThermWebConnectionError(OpenThermWebApiError):
    """Raised when the API cannot be reached or returns an unexpected error."""


class OpenThermWebApi:
    """Class to communicate with OpenTherm Webapi."""

    controller: OpenThermController

    def __init__(
        self, session: aiohttp.ClientSession, host: str, api_token: str
    ) -> None:
        """Initialize."""
        self._session = session
        self.host = host.rstrip("/")
        self.api_token = api_token

    def _headers(self) -> dict[str, str]:
        """Return headers for authenticated requests."""
        return {
            "Content-Type": "application/json",
            "X-Api-Key": self.api_token,
        }

    def _url(self, path: str) -> str:
        """Build an absolute API URL."""
        return f"{self.host}{path}"

    async def _request(
        self, method: str, path: str, **kwargs: Any
    ) -> dict[str, Any] | None:
        """Perform an HTTP request and map failures to API exceptions."""
        try:
            async with self._session.request(
                method,
                self._url(path),
                headers=self._headers(),
                timeout=aiohttp.ClientTimeout(total=TIMEOUT),
                **kwargs,
            ) as response:
                if response.status in (401, 403):
                    raise OpenThermWebAuthError("Invalid authentication")
                try:
                    response.raise_for_status()
                except aiohttp.ClientResponseError as err:
                    raise OpenThermWebConnectionError(
                        f"Unexpected response from OpenTherm Web: {response.status}"
                    ) from err

                if method.upper() == "GET":
                    return await response.json()
                await response.read()
                return None
        except OpenThermWebApiError:
            raise
        except (TimeoutError, aiohttp.ClientError) as err:
            raise OpenThermWebConnectionError(
                "Unable to connect to OpenTherm Web"
            ) from err

    async def authenticate(self) -> None:
        """Test connection and authentication."""
        await self._request("GET", "/opentherm/devices")

    def get_controller(self) -> OpenThermController:
        """Get controller."""
        return self.controller

    async def refresh_controller(self) -> OpenThermController:
        """Retrieve controller."""
        data = await self._request("GET", "/opentherm/controller")
        if data is None:
            raise OpenThermWebConnectionError("Empty response from OpenTherm Web")
        self.controller = OpenThermController(data)
        return self.controller

    async def push_change(self) -> None:
        """Push controller."""
        await self._request(
            "PUT", "/opentherm/controller", json=self.controller.get_json()
        )

    async def set_room_temperature(self, temperature: float) -> None:
        """Set room temperature."""
        await self.refresh_controller()
        self.controller.room_setpoint = temperature
        await self.push_change()

    async def set_dhw_temperature(self, temperature: float) -> None:
        """Set domestic hot water temperature."""
        await self.refresh_controller()
        self.controller.dhw_setpoint = temperature
        await self.push_change()

    async def set_dhw_away_mode(self, away_mode: bool) -> None:
        """Set away mode."""
        await self.refresh_controller()
        self.controller.dhw_away = away_mode
        await self.push_change()

    async def set_hvac_mode(self, enabled: bool) -> None:
        """Set HVAC mode."""
        await self.refresh_controller()
        self.controller.chw_away = not enabled
        await self.push_change()
