# robot-tokens-ardupilot

A [robot-tokens](https://github.com/fitzyracing1/robot-tokens) adapter that
turns [ArduPilot](https://github.com/ArduPilot/ardupilot) battery telemetry
into token spends. Energy used is priced as `electricity` (watt-hours).
ArduPilot's `current_consumed` (milliamp-hours) is the preferred meter.

This is an unofficial adapter. It is not part of ArduPilot, and nothing
here is submitted to the ArduPilot project. Messages can be dicts or
objects with BATTERY_STATUS fields; CI does not install ArduPilot,
pymavlink, or a simulator.

## Install

```bash
pip install git+https://github.com/fitzyracing1/robot-tokens-ardupilot.git@feat/initial
```

Until the implementation PR is merged, install from the `feat/initial` branch
as shown. Depends on [robot-tokens](https://github.com/fitzyracing1/robot-tokens).

## Usage

```python
from robot_tokens import Wallet
from robot_tokens_ardupilot import ArduPilotBatteryTokenBridge

wallet = Wallet(balance=100, cap=80)
bridge = ArduPilotBatteryTokenBridge(wallet, capacity_wh=40)
bridge.update(mavlink_battery_status_msg)
tick = bridge.update(next_msg)
```

Preferred measurement, in order: an increase in `current_consumed` (mAh),
then `voltage * current * dt`, then a drop in `battery_remaining` against
a known pack capacity.

## License

MIT. Copyright (c) 2026 Joshua Almeida
