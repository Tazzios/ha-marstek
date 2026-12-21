Version: 2.4  
New: Support for [Omnibattery](https://github.com/ffunes/Omnibattery) (replaces Marstek Venus Energy Manager)  
Changed: Order by State of Charge is now off at 0 (was below 5)  
Improved: Batteries with unknown SOC are skipped  
Improved: Remainder of the setpoint goes to the first battery, balancing power capped at max battery power  
Improved: Offset entities accept decimals and kW  
Improved: Automation mode single, no "already running" warnings; trigger ignores attribute changes  
Improved: Mode select failures no longer stop the whole run  
Fix: Grid limit check with setpoint template had the wrong sign  
Fix: Priority offset template was never applied  
Fix: Standby mode was resent every cycle  
Fix: Setpoints of 0 were rewritten every cycle  
Fix: Error when grid sensor is unknown/unavailable (setpoint 0 again)  
Fix: Multiple matching entities produced an invalid entity id  

Version: 2.3  
Fix: custom template now sets raw_setpoint instead of corrected_net_load.  

Version: 2.2  
New: Smoothing near target  
New: Option to force modbus (rs485) to enable  
Improved: Setpoint to 0 when grid entity is unknown  
Improved: Apply smoothing and min/max difference limits only inside the target range  
Improved: Apply the min/max difference limits after smoothing  
Fix: Devices named lilygo_rs485 won't causes an error  

Version: 2.1  
New: Support for [Marstek Venus Energy Manager](https://github.com/ffunes/Marstek-Venus-Energy-Manager)  
Improved: entity regex recognition  
Improved: debug messages numbered and added entity names in debug  

Version 2.0  
Breaking: Sort by SOC is now a integer instead of boolean  
New: Start condition  
New: Adjustable Sort by SOC percentages  
New: Stop action  
New: Setpoint template  
Fix: Sort by SOC was always applied  
Improved: Blueprint inputs, reordered inputs, update text and collapsed sections  
Improved: Code, split max difference and absolute limit  
Improved: Code, search entities in one place  
  
Version: 1.9  
New: [HA integration marstek venus modbus](https://github.com/ViperRNMC/marstek_venus_modbus/tree/main) support  

Version: 1.8 Let's go smooth!  
Breaking: smoothing is renamed to smoothing_max_watts  
New: minimum different in setpoint change  
New: Smoothing factor above delta x   
New: Smoothing factor when passing zero  

Version: 1.7  
New: Support for [fonske M5stack](https://github.com/fonske/MarstekVenus-M5stackRS485) and [fonske Lilygo](https://github.com/fonske/MarstekVenus-LilygoRS485)  
Fix: variable name in battery ac power calculation #4

Version: 1.6  
Improved: less modbus updates  
fix: Rewrite, keep SOC`s within 10% of each other  
New: Debugging shown in trace

Version: 1.5  
New: Keep SOC`s within 10% of each other

Version: 1.4  
New: Added max power  
Improved: removed unused parameters  
Improved: code variable order

Version: 1.3  
New: Added minimum power  
Fix: max power 2500 instead of 2200  
Improved: changed priority offset default to day of year.  

Version: 1.2  
**Breaking change**: 'Minimum power setpoint' is inverted and renamed to 'Maximum Charge'  
New: Checks the soc during running the script for min and max.  
Improved: Refactored min and max power setpoints, also new renamed.  
Improved: Structured and reordered the settings in sections.   
Improved: set default interval and timeout time.

Version: 1.1  
New:  Target range instead of one setpoint.  

Version: 1.0  
Edited PimDoos: [HA Sessy NOM](https://github.com/PimDoos/ha-sessy-examples/tree/main) to work with Marstek and lilygo modbus [MarstekVenus-LilygoRS485](https://github.com/Superduper1969/MarstekVenus-LilygoRS485).  
Features:
- Rotates battery priority to ensure equal usage over time  
- Dynamic load balancing across multiple batteries  
- SOC-based inclusion/exclusion for optimal battery health  
- Optional offsets for other power consumers (e.g., EV chargers)  
- Smooth transitions between setpoints to prevent sudden battery stress  

