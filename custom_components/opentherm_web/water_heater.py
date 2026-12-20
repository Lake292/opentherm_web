"""Platform for water heater integration."""
from __future__ import annotations

from typing import Any

from homeassistant.components.water_heater import (
    STATE_GAS,
    WaterHeaterEntity,
    WaterHeaterEntityFeature,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import ATTR_TEMPERATURE, STATE_OFF, UnitOfTemperature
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
    """Add water_heater for passed config_entry in HA."""
    coordinator = hass.data[DOMAIN][config_entry.entry_id]
    async_add_entities(
        [OpenThermWaterHeater(coordinator, coordinator.data.web_api)]
    )


class OpenThermWaterHeater(
    CoordinatorEntity[OpenThermWebCoordinator], WaterHeaterEntity
):
    """Class that represents WaterHeater entity."""

    _attr_native_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_supported_features = (
        WaterHeaterEntityFeature.TARGET_TEMPERATURE
        | WaterHeaterEntityFeature.AWAY_MODE
        | WaterHeaterEntityFeature.OPERATION_MODE
        | WaterHeaterEntityFeature.ON_OFF
    )
    _attr_operation_list = [STATE_GAS, STATE_OFF]

    controller: OpenThermController
    web_api: OpenThermWebApi

    def __init__(
        self,
        coordinator: OpenThermWebCoordinator,
        web_api: OpenThermWebApi,
    ) -> None:
        """Initialize WaterHeater entity."""
        super().__init__(coordinator, context=web_api)
        self.web_api = web_api
        self.controller = web_api.get_controller()
        self._attr_unique_id = f"water_heater_{self.controller.device_id}"
        self._attr_name = "Water Heater"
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
        if self.controller.dhw_away or self.controller.dhw_setpoint == 0:
            self._attr_icon = "mdi:water-boiler-off"
            self._attr_current_operation = STATE_OFF
        else:
            self._attr_icon = "mdi:water-boiler-auto"
            self._attr_current_operation = STATE_GAS

        self._attr_native_current_temperature = self.controller.dhw_temperature
        self._attr_native_target_temperature = self.controller.dhw_setpoint
        self._attr_is_away_mode_on = self.controller.dhw_away

    async def async_set_temperature(self, **kwargs: Any) -> None:
        """Set new target temperature."""
        if (temperature := kwargs.get(ATTR_TEMPERATURE)) is None:
            return
        await self.web_api.set_dhw_temperature(temperature)
        await self.coordinator.async_request_refresh()

    async def async_set_operation_mode(self, operation_mode: str) -> None:
        """Set new operation mode."""
        if operation_mode == STATE_OFF:
            await self.web_api.set_dhw_away_mode(True)
        elif operation_mode == STATE_GAS:
            await self.web_api.set_dhw_away_mode(False)
        else:
            return
        await self.coordinator.async_request_refresh()

    async def async_turn_away_mode_on(self) -> None:
        """Turn on away mode."""
        await self.web_api.set_dhw_away_mode(True)
        await self.coordinator.async_request_refresh()

    async def async_turn_away_mode_off(self) -> None:
        """Turn off away mode."""
        await self.web_api.set_dhw_away_mode(False)
        await self.coordinator.async_request_refresh()

    async def async_turn_on(self, **kwargs: Any) -> None:
        """Turn on the water heater."""
        await self.async_set_operation_mode(STATE_GAS)

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off the water heater."""
        await self.async_set_operation_mode(STATE_OFF)
