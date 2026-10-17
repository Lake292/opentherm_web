"""OpenTherm Controller."""
from typing import Any


class OpenThermController:
    """Class that represents the data object that holds the data."""

    def __init__(self, data: dict[str, Any]) -> None:
        """Initialize."""
        self.device_id = data.get("deviceId")
        self.dhw_setpoint = data.get("dhwSetpoint")
        self.chw_setpoint = data.get("chwSetpoint")
        self.room_setpoint = data.get("roomSetpoint")
        self.chw_away = data.get("chwAway")
        self.dhw_away = data.get("dhwAway")
        self.chw_temperature = data.get("chwTemperature")
        self.dhw_temperature = data.get("dhwTemperature")
        self.room_temperature = data.get("roomTemperature")
        self.outside_temperature = data.get("outsideTemperature")
        self.chw_active = data.get("chwActive")
        self.dhw_active = data.get("dhwActive")

    def get_json(self) -> dict[str, Any]:
        """Get json."""
        return {
            "deviceId": self.device_id,
            "roomSetpoint": self.room_setpoint,
            "dhwSetpoint": self.dhw_setpoint,
            "chwAway": self.chw_away,
            "dhwAway": self.dhw_away,
        }
