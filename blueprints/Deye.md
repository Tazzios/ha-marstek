# Deye X Range OM Blueprint

Variant of the Marstek blueprint for **Deye hybrid inverters** (e.g. via the [Solarman integration](https://github.com/davidrapan/ha-solarman)).

[![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2FTazzios%2Fha-marstek%2Fblob%2Fmain%2Fblueprints%2Fdeye%2520x%2520range%2520om%2520blueprint.yaml)

## How it works
The inverter stays in its own work mode (e.g. *Zero Export To CT*). The blueprint calculates a battery setpoint from the grid sensor and target range (same logic as the Marstek version) and converts it to Ampere:

- Discharge → *Battery Max Discharging Current* = setpoint / voltage, charge current 0.
- Charge → *Battery Max Charging Current* = setpoint / voltage, discharge current 0.
- Inside the target range → ramps to 0 with the smoothing factor.
- With a **setpoint template** and a negative setpoint, the optional *Battery Grid Charging* switch is turned on (forced charging). Your Time of Use program must allow grid charging. The grid target range is still respected, so widen it when you want to charge from the grid.

## Required entities
| Input | Solarman example |
|---|---|
| Battery power (discharge = positive, or use *Invert*) | `sensor.<inverter>_battery_power` |
| Battery SOC | `sensor.<inverter>_battery` |
| Max charge current | `number.<inverter>_battery_max_charging_current` |
| Max discharge current | `number.<inverter>_battery_max_discharging_current` |
| Optional: battery voltage, grid charging switch, grid charging current | |

## Differences with the Marstek version
- Single inverter, entities are selected directly (no name search), so no battery rotation/balancing.
- Writes only when the current changes at least *Minimum current change* (fewer writes to the inverter).
- Stops cleanly when the grid or battery power sensor is unavailable.
- Stop action *Release control* sets the currents back to their maximum, so the inverter manages the battery itself.

## Limitations
- Untested on real hardware, check the debug log first.
- Deye only limits; with zero export it never discharges more than the house load.
