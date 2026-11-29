"""Parse ArduPilot BATTERY_STATUS-shaped messages and spend tokens for energy used."""

from __future__ import annotations

from typing import Any, Mapping, Optional, Union

from robot_tokens import Wallet
from robot_tokens.amount import AmountLike
from robot_tokens.battery import BatterySample, BatteryTokenBridge, EnergyTick
from robot_tokens.prices import PriceList

UINT16_MAX = 65535
UNMEASURED_CURRENT = -1
UNMEASURED_CONSUMED = -1
UNMEASURED_REMAINING = -1


def _attr(message: Union[Mapping[str, Any], Any], *names: str, default: Any = None) -> Any:
    for name in names:
        if isinstance(message, Mapping) and name in message:
            return message[name]
        if hasattr(message, name):
            return getattr(message, name)
    return default


def _as_amount(value: Optional[AmountLike]) -> Optional[AmountLike]:
    if value is None:
        return None
    if isinstance(value, float):
        return format(value, ".12g")
    return value


def parse_ardupilot_battery_status(message: Union[Mapping[str, Any], Any]) -> BatterySample:
    """Build a BatterySample from an ArduPilot BATTERY_STATUS-like object or dict.

    ArduPilot fills the common MAVLink ``BATTERY_STATUS`` message and typically
    reports a reliable ``current_consumed`` in milliamp-hours. Units:

    * ``voltages[0]`` in millivolts (UINT16_MAX if unmeasured)
    * ``current_battery`` in centiamperes, -1 if unmeasured
    * ``current_consumed`` in milliamp-hours (preferred), -1 if unmeasured
    * ``battery_remaining`` in percent, -1 if unmeasured

    Already-converted ``voltage_v`` / ``current_a`` / ``consumed_mah`` fields
    are also accepted. This function does not import pymavlink.
    """
    voltage_v = _attr(message, "voltage_v", default=None)
    if voltage_v is None:
        millivolts = _attr(message, "voltages")
        if millivolts:
            first = millivolts[0]
            if first not in (None, UINT16_MAX, 0):
                voltage_v = first / 1000 if isinstance(first, (int, float)) else first

    current_a = _attr(message, "current_a", default=None)
    if current_a is None:
        current_raw = _attr(message, "current_battery", default=None)
        if current_raw is not None and current_raw != UNMEASURED_CURRENT:
            current_a = current_raw / 100

    consumed = _attr(message, "consumed_mah", "current_consumed", default=None)
    if consumed == UNMEASURED_CONSUMED:
        consumed = None
    remaining = _attr(message, "remaining_percent", "battery_remaining", default=None)
    if remaining == UNMEASURED_REMAINING:
        remaining = None

    timestamp_s = _attr(message, "timestamp_s", default=None)
    if timestamp_s is None:
        boot_ms = _attr(message, "time_boot_ms", "time_usec", default=None)
        if boot_ms is not None:
            # time_usec is microseconds on some ArduPilot streams.
            if _attr(message, "time_usec", default=None) is boot_ms:
                timestamp_s = boot_ms / 1_000_000
            else:
                timestamp_s = boot_ms / 1000

    return BatterySample(
        voltage_v=_as_amount(voltage_v),
        current_a=_as_amount(current_a),
        remaining_percent=_as_amount(remaining),
        consumed_mah=_as_amount(consumed),
        timestamp_s=_as_amount(timestamp_s),
    )


class ArduPilotBatteryTokenBridge:
    """Spend electricity tokens as ArduPilot battery telemetry reports energy use."""

    def __init__(
        self,
        wallet: Wallet,
        *,
        capacity_wh: Optional[AmountLike] = None,
        good: str = "electricity",
        prices: Optional[PriceList] = None,
        reason: str = "ardupilot battery energy",
    ) -> None:
        self.inner = BatteryTokenBridge(
            wallet,
            capacity_wh=capacity_wh,
            good=good,
            prices=prices,
            reason=reason,
        )
        self.wallet = wallet

    def reset(self) -> None:
        self.inner.reset()

    def update(self, message: Union[Mapping[str, Any], Any, BatterySample]) -> Optional[EnergyTick]:
        if isinstance(message, BatterySample):
            sample = message
        else:
            sample = parse_ardupilot_battery_status(message)
        return self.inner.update(sample)
