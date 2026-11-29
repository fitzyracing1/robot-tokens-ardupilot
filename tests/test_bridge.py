from decimal import Decimal
from types import SimpleNamespace

from robot_tokens import Wallet

from robot_tokens_ardupilot import (
    ArduPilotBatteryTokenBridge,
    parse_ardupilot_battery_status,
)


def test_parse_prefers_current_consumed():
    sample = parse_ardupilot_battery_status(
        SimpleNamespace(
            voltages=[16800, 65535],
            current_battery=250,
            current_consumed=1500,
            battery_remaining=65,
            time_boot_ms=4000,
        )
    )
    assert sample.voltage_v == "16.8"
    assert sample.current_a == "2.5"
    assert sample.consumed_mah == 1500
    assert sample.remaining_percent == 65
    assert sample.timestamp_s == "4"


def test_time_usec_is_converted():
    sample = parse_ardupilot_battery_status({"time_usec": 2_500_000, "voltage_v": "12"})
    assert sample.timestamp_s == "2.5"


def test_consumed_mah_is_the_preferred_spend_method():
    wallet = Wallet(balance=50)
    bridge = ArduPilotBatteryTokenBridge(wallet, capacity_wh=20)
    first = {
        "voltages": [12000],
        "current_battery": 100,
        "current_consumed": 200,
        "battery_remaining": 90,
        "time_boot_ms": 0,
    }
    second = {
        "voltages": [12000],
        "current_battery": 100,
        "current_consumed": 700,
        "battery_remaining": 85,
        "time_boot_ms": 1000,
    }
    assert bridge.update(first) is None
    tick = bridge.update(second)
    assert tick is not None
    assert tick.method == "consumed_mah"
    # 500 mAh at 12 V = 6 Wh = 6 tokens
    assert tick.watt_hours == Decimal(6)
    assert tick.tokens == Decimal(6)


def test_percent_fallback_when_mah_unmeasured():
    wallet = Wallet(balance=50)
    bridge = ArduPilotBatteryTokenBridge(wallet, capacity_wh=20)
    bridge.update({"battery_remaining": 80, "current_consumed": -1})
    tick = bridge.update({"battery_remaining": 70, "current_consumed": -1})
    assert tick is not None
    assert tick.method == "percent"
    assert tick.watt_hours == Decimal(2)
