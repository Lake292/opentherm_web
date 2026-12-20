"""Platform for climate integration."""
from __future__ import annotations

from typing import Any

from homeassistant.components.climate import (
    ClimateEntity,
    ClimateEntityFeature,
    HVACAction,
    HVACMode,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from . import OpenThermWebCoordinator
from .const import DOMAIN, MANUFACTURER
from .opentherm_controller import OpenThermController
from .opentherm_web_api import OpenThermWebApi


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Add climate for passed config_entry in HA."""
    coordinator = hass.data[DOMAIN][config_entry.entry_id]
    async_add_entities([OpenThermClimate(coordinator, coordinator.data.web_api)])


class OpenThermClimate(CoordinatorEntity[OpenThermWebCoordinator], ClimateEntity):
    """Class that represents Climate entity."""

    _attr_hvac_modes = [HVACMode.AUTO, HVACMode.OFF]
    _attr_hvac_mode = HVACMode.AUTO
    _attr_target_temperature_step = 0.1
    _attr_supported_features = (
        ClimateEntityFeature.TARGET_TEMPERATURE
        | ClimateEntityFeature.TURN_OFF
        | ClimateEntityFeature.TURN_ON
    )
    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS

    controller: OpenThermController
    web_api: OpenThermWebApi

    def __init__(
        self,
        coordinator: OpenThermWebCoordinator,
        web_api: OpenThermWebApi,
    ) -> None:
        """Initialize Climate Entity."""
        super().__init__(coordinator, context=web_api)
        self.web_api = web_api
        self.controller = web_api.get_controller()
        self._attr_unique_id = f"climate_{self.controller.device_id}"
        self._attr_name = "Thermostat"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self.controller.device_id)},
            name="OpenThermWeb",
            manufacturer=MANUFACTURER,
        )
        self.refresh()

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated data from the coordinator."""
        self.refresh()
        super()._handle_coordinator_update()

    def refresh(self) -> None:
        """Handle updated data from the coordinator."""
        self.controller = self.coordinator.data.web_api.get_controller()
        self._attr_native_current_temperature = self.controller.room_temperature
        self._attr_native_target_temperature = self.controller.room_setpoint

        if not self.controller.chw_away:
            self._attr_hvac_mode = HVACMode.AUTO
            if self.controller.chw_active:
                self._attr_icon = "mdi:radiator"
                self._attr_hvac_action = HVACAction.HEATING
            else:
                self._attr_icon = "mdi:radiator-off"
                self._attr_hvac_action = HVACAction.IDLE
        else:
            self._attr_hvac_mode = HVACMode.OFF
            self._attr_hvac_action = HVACAction.OFF
            self._attr_icon = "mdi:radiator-disabled"

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set new target temperature."""
        if (temperature := kwargs.get(ATTR_TEMPERATURE)) is None:
            return

        await self.web_api.set_room_temperature(temperature)
        await self.coordinator.async_request_refresh()

    async def async_set_hvac_mode(self, hvac_mode: HVACMode) -> None:
        """Set HVAC mode."""
        if hvac_mode not in (HVACMode.AUTO, HVACMode.OFF):
            return

        await self.web_api.set_hvac_mode(hvac_mode == HVACMode.AUTO)
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self) -> None:
        """Turn off heating."""
        await self.async_set_hvac_mode(HVACMode.OFF)

    async def async_turn_on(self) -> None:
        """Turn on heating."""
        await self.async_set_hvac_mode(HVACMode.AUTO)
