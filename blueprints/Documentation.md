# X Range on the Meter - Documentation
This documentation is (about) the same for Sessy and Marstek.

## Index
- [Getting Started](#getting-started)
- [Inputs overview](#inputs-overview)
- [Key Concepts](#key-concepts)

# Getting Started

To successfully configure the blueprint, you need to fill in atleast the following fields:

- **Battery's**: Select the batteries you want to use.
- **Grid**: measuring grid net consumption.
- **Grid target minimum value**: Set the minimum value the system should aim for.
- **Grid target maximum value**: Set the maximum value the system should aim for.
 
# Inputs overview
Complete reference guide for all configuration inputs in the battery control blueprint.


## Battery Selection Section

| Field | Explanation | Example |
|-------|-------------|---------|
| **Batteries** | Select one or more Battery devices to control. | Select "Marstek Venus Modbus" and "Marstek m1" |
| **Minimum State of Charge** | Batteries below this level won't participate during discharge. Prevents over-discharging. Range: 0-50% | Set to 20 to prevent discharging below 20% SoC |
| **Maximum State of Charge** | Batteries above this level won't participate during charge. Prevents over-charging. Range: 50-100% | Set to 90 to stop charging when batteries reach 90% SoC |
| **Force RS485 enable** | Attempts to enable RS485/Modbus control before controlling the batteries. | This is useful when the battery's RS485 could be disabled. | 


## Battery Rotation Section

| Field | Explanation | Example |
|-------|-------------|---------|
| **Order by State of Charge** | Percentage step (0-50, default 10). Batteries are ordered by State of Charge, rounded in steps of this value, so they stay within x% of each other. **0 = off**, then the priority offset template is used. | 10 keeps SoC's within 10%; 0 uses the priority offset template |
| **Priority offset template** | Template to rotate battery priority based on a calculated value. Only used if "Order by State of Charge" is 0. | `{{ now().timetuple().tm_yday }}` rotates daily or `{{ now().hour }}` rotates hourly (not recommended) |



## Power Section

| Field | Explanation | Example |
|-------|-------------|---------|
| **Battery Minimum power** | Minimum power (W) required to activate a single battery for charge or discharge. Prevents inefficient small power operations. Range: 0-2500W | Set to 50 to avoid activating batteries for loads under 50W |
| **Max optimal power** | Power threshold (W) before distributing load across multiple batteries. Below this uses one battery; above this distributes load. Range: 50-2500W | With 2000W: 1500W uses 1 battery; 2500W uses 2 batteries |
| **Battery maximum power** | Maximum power (W) a single battery can output for charge or discharge. Protects battery from overcurrent. Range: 50-2500W | Set to 3000 for high-capacity; 2000 for smaller batteries |
| **Maximum charging** | Maximum total charging power (W) across all batteries combined. Set to 0 to disable charging entirely. Range: 0-12000W | Set to 8000 to limit total charging to 8kW max |
| **Maximum discharging** | Maximum total discharging power (W) across all batteries combined. Set to 0 to disable discharging entirely. Range: 0-12000W | Set to 10000 to limit total discharging to 10kW max |

## Setpoint Section
A **setpoint** is the target power value (in Watts) that the blueprint calculates to control your batteries. It tells the batteries how much power they should charge or discharge to maintain your desired grid operating point.

| Field | Explanation | Example |
|-------|-------------|---------|
| **Grid** | Select the grid power sensor measuring net consumption. Must be a power sensor with kW or W unit. Positive = grid import, negative = grid export. | Select `sensor.grid_power` or `sensor.net_consumption` |
| **Grid target minimum value** | Lower limit of grid target band (W). When the grid value falls below this (more export), batteries charge to return to band. Range: -25000 to 25000W | Set to -500: below -500W (export) batteries charge |
| **Grid target maximum value** | Upper limit of grid target band (W). When the grid value exceeds this (more import), batteries discharge to return to band. Range: -25000 to 25000W | Set to 500: above 500W (import) batteries discharge |

## Advanced setpoint settings
Options to adjust or override the setpoint.

| Field | Explanation | Example |
|-------|-------------|---------|
| **Offset entities** | Optional sensors (sensor, number, input_number; W or kW, decimals allowed) whose values are subtracted from grid reading. Excludes certain loads from affecting battery control. Default: none (empty list) | Select `sensor.car_charger_power` and `sensor.pool_heater` to exclude them |
| setpoint template | Custom Jinja2 template that is used directly as the setpoint (W): **positive = discharge, negative = charge**. Blueprint variables are available. All other logic (smoothing, limits, battery selection) is still applied. **Important:** the grid target settings now act as grid limits: the setpoint is corrected when it would push the grid outside the target range. Set a wide grid target range if the template should be followed freely (the default -200 to 200W will limit it often). | `{{ -1 * states('sensor.solar_power') \| float(0) }}` charge with solar power only (negative = charge). `{{ states('input_number.dao_marstek_power') \| float(0) * -1 }}` Get the setpoint from [Day Ahead Optimizer](https://github.com/corneel27/day-ahead), check the sign of your source. |

## Smoothing Section

| Field | Explanation | Example |
|-------|-------------|---------|
| **smoothing factor when passing zero** | Special damping factor when crossing zero (switching between charge/discharge). Lower prevents rapid oscillation. Range: 0.01-1. Default: 0.3 | `0.2` = cautious 5-step crossing; prevents flipping between modes |
| **Smoothing above** | Applies the smoothing factor only when the (discharge) setpoint is above this threshold (W). At or below it no smoothing is used. Range: 0-5000W | With 1000W: setpoints up to 1000W apply instantly; above 1000W the smoothing factor is used |
| **Smoothing factor** | Damping factor for exponential smoothing (0.01-1). Lower = slower response, more stable; higher = faster response. 1 = no smoothing. Default: 0.7 | `0.5` = change is 50% toward target per cycle; `0.9` = very gradual 9-step response |
| **Smoothing near targets** |	Additional smoothing range around the configured grid target limits. When approaching a target boundary, the target smoothing factor can be used. Outside the target range it will not be applied. Range: 0-2000W.	| 150W applies additional smoothing within 150W of the  (min/max)target.  | 
| **Smoothing factor near target**|	Smoothing factor used when approaching the grid target limits. 1 disables this additional smoothing. Range: 0.01-1. |	0.5 slows the final approach to the target|
| **Minimum difference** | Hysteresis value (W) - minimum change between old and new setpoint to trigger action. Prevents frequent switching due to noise. Range: 0-500W | Set to 50 to ignore changes smaller than 50W |
| **Maximum difference** | Maximum allowed change (W) between old and new setpoint per cycle. Limits ramp rate to avoid spikes . Range: 50-10000W | Set to 1000 to limit power changes to 1kW per update cycle |

Order of smoothing
The smoothing settings are active within the min/max target range of when min/max target are set the same. The smoothing options are evaluated in the order shown. Only one smoothing factor is selected. After the selected smoothing is applied, the minimum and maximum difference limits are always applied.

       ┌─────────────────────┐
       │ Zero crossing?      │── Yes ──> sf = smoothing_factor_zero
       └──────────┬──────────┘
                  │ No
                  ▼
       ┌─────────────────────┐
       │ Near target?        │── Yes ──> sf = smoothing_near_targets_factor
       └──────────┬──────────┘
                  │ No
                  ▼
       ┌─────────────────────┐
       │ Setpoint >          │── Yes ──> sf = smoothing_factor
       │ smoothing_above?    │
       └──────────┬──────────┘
                  │ No
                  ▼
              sf = 1
           (no smoothing)
                  │
                  ▼
       ┌─────────────────────┐
       │ Calculate setpoint  │
       │ with selected sf    │
       │ or no smoothing     │
       └──────────┬──────────┘
                  │
                  ▼
       ╔═════════════════════╗
       ║ ALWAYS              ║
       ║ Apply min/max       ║
       ║ difference limits   ║
       ╚══════════╤══════════╝
                  │
                  ▼
             Final setpoint


## Script Section

| Field | Explanation | Example |
|-------|-------------|---------|
| **Start condition** | Optional conditions that must be true to activate automation. Allows time-based or mode-based control. Default: none (always active) | Only run if `input_boolean.battery_enabled = on` or during `time: before: "22:00"`. Make a dropdown helper to choose which blueprint has to run. `input_select.Marstek_control.state = "NOM"` |
| **Stop action** | Action when start condition is not met. Options: "Run script with setpoint 0" or "Do not run the script". When you use the "do not run" option understand that the battery will continue what is was doing. Default: "Run script with setpoint 0" | Select "Do not run the script" to completely pause during night hours |
| **Additional stop actions** | Custom action(s) when start condition is not met. | Stop the battery if you selected the "Do not run the script" at stop action. notification, add extra delay, Stop the automation it self, start another |
| **Update interval** | Minimum time to wait between accepting new grid data updates. Default: 10 seconds | Set to 5 seconds for fast-responding systems; 30 seconds for stable/slow systems |
| **Debug** | Enable debug logging to Home Assistant trace/logbook. Shows all variables during execution for troubleshooting. Default: false | Enable to see setpoint calculations, battery activation, and offsets |

# Key Concepts

## Supported integrations
ESPHome (fonske / Superduper1969), [marstek_venus_modbus](https://github.com/ViperRNMC/marstek_venus_modbus) and [Omnibattery](https://github.com/ffunes/Omnibattery). The blueprint sets the mode per integration (standby/stop/None, charge, discharge). Entities are found by name (English, Dutch and German).

## Setpoint sign
Positive setpoint = discharge, negative = charge. The remainder of the setpoint (rounding) goes to the first battery, per battery power is capped at `Battery maximum power`.

## Load Balancing Example
With `Max optimal power` = 2000W, `Battery maximum power` = 2500W and 3 batteries:
- 1500W load → uses 1 battery at 1500W
- 4000W load → distributes across 2 batteries (2000W each)
- 6600W load → distributes across 3 batteries (2200W each)

## SoC Sorting Example
With `Order by State of Charge` on 10% and `setpoint < 0` (charging):
- Battery A: 80% SoC (rounded up to 90%)
- Battery B: 42% SoC (rounded up to 50%)
- Battery C: 68% SoC (rounded up to 70%)

When discharging the SoC is rounded down instead and the order is reversed (highest first). Batteries with an unknown SoC are placed last.
- Charging order: B → C → A (lowest to highest, ensures balanced aging)

## Grid target Example
**Grid zero**, min 0 and max 0.  
**Charge only**, min 0 and max 5000. solar charging  
**Discharge only**, min -5000 and max 0.  
**Full charge**, min 5000 and max 5000.  
**Full discharge**, min -5000 and max -5000.  

Depending on your amount of battery`s and grid use you maybe need an higher value then 5000.
Other ways to control this is by adjusting min/Max charging to zero under Power or to create an own setpoint with 'setpoint template'.

## Deadband Example
With `Target minimum value` = -200W and `Target maximum value` = 200W:
- Grid exports 0-200W → no action (within band)
- Grid exports 250W → batteries charge to return to band
- Grid imports 0-200W → no action (within band)
- Grid imports 250W → batteries discharge to return to band

### Smoothing Formula
When crossing zero with `smoothing factor when passing zero` = 0.3:
new_setpoint = (0.3 × raw_setpoint) + (0.7 × battery_current_power)

**Example:**
- Current battery power: -1000W (charging)
- Raw setpoint: +500W (discharge)
- Calculation: (0.3 × 500) + (0.7 × -1000) = 150 - 700 = -550W
- Result: Gradual transition from -1000W to +500W instead of immediate switch


---
