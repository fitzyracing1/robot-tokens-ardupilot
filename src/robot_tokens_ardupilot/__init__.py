"""ArduPilot / MAVLink battery telemetry as robot-tokens energy spending."""

from .bridge import ArduPilotBatteryTokenBridge, parse_ardupilot_battery_status

__version__ = "0.1.0"

__all__ = [
    "ArduPilotBatteryTokenBridge",
    "parse_ardupilot_battery_status",
    "__version__",
]
