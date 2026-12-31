# Hive Package Documentation

Hive controls central heating and hot water. This package keeps the Hive devices aligned with Home Assistant schedules, protects holiday mode, records heating/hot-water runtime, and raises alerts if Hive or hot-water heating appears to fail.

Source YAML: `hive.yaml`

| Contents | Count |
|----------|-------|
| Automations | 10 |
| Scripts | 8 |
| Schedules | 2 |
| Helpers | 1 input boolean, 1 input datetime, 1 input number |
| Template entities | 3 binary sensors, 1 sensor |
| History-stat sensors | 12 |

## Quick Summary

| Area | What Happens |
|------|--------------|
| Central heating schedule | Works out the wanted temperature from the schedule, day type and overrides, then sends it to `climate.hive_climate`. It is checked every 5 minutes, so a missed command, including switch-off, is sent again. |
| Changes made by hand | A temperature set on the thermostat stays until the wanted temperature next changes. |
| Stay on | Keeps the heating at 22 C after the evening switch-off until a chosen time, for one night. |
| Days off | Weekdays that are bank or school holidays follow the Saturday times. |
| Auto-mode warning | Notifies Danny if the thermostat is switched to `auto`. |
| Unavailable warning | Notifies Danny and Terina if `climate.hive_climate` is unavailable for 1 hour. |
| Hot-water schedule | Turns `select.hive_water_mode` to `heat` or `off` based on `schedule.hot_water`. |
| Holiday protection | `Holiday` mode sets heating to 7 C. Hot-water schedule actions are skipped or reversed. |
| Hot-water safety timer | Starts a 30-minute timer when hot water turns on, then warns if pump temperature is still below 40 C. |

## Everyday Flow

```mermaid
flowchart TB
    HeatingSchedule[schedule.central_heating] --> Wanted[sensor.central_heating_wanted_temperature]
    DayOff[binary_sensor.central_heating_day_off] --> Wanted
    StayOn[input_boolean.central_heating_stay_on] --> Wanted
    Wanted --> HeatingAuto[Heating automation]
    HeatingAuto --> HiveClimate[climate.hive_climate]
    HotWaterSchedule[schedule.hot_water] --> HotWaterAuto[Hot-water automations]
    HotWaterAuto --> HiveWater[select.hive_water_mode]
    HiveWater --> Timer[timer.hot_water_on]
    Timer --> PumpCheck[sensor.central_heating_pump_temperature]
    HomeMode[input_select.home_mode] --> Wanted
    HomeMode --> HotWaterAuto
```

## Automations

| Automation | ID | Trigger | Result |
|------------|----|---------|--------|
| `HVAC: Heating Mode Changed To Automatic` | `1666470473973` | `climate.hive_climate` becomes `auto` | Sends Danny a direct warning if central-heating automations are enabled. |
| `HVAC: Set Heating Temperature` | `1666470473974` | `sensor.central_heating_wanted_temperature` changes, a boost ends, automations are enabled, the thermostat changes, or every 5 minutes | Calls `script.check_and_run_central_heating`. Logs a change made by hand. |
| `HVAC: Clear Stay On` | `1798718400000` | The chosen time, or 06:00 if a time before then was missed | Turns off `input_boolean.central_heating_stay_on`. |
| `HVAC: Unavailable` | `1740955286496` | `climate.hive_climate` unavailable for 1 hour | Notifies Danny and Terina. |
| `HVAC: Hot Water Mode Changed` | `1666470473972` | `select.hive_water_mode` turns `on` | Logs the mode; in `Holiday` mode, notifies Danny and turns hot water off. |
| `Central Heating: Turn On Hot Water` | `1662589192400` | `schedule.hot_water` on | Turns hot water on unless disabled, already on, holiday mode, or Eddi cycle energy is above cutoff. |
| `Central Heating: Turn Off Hot Water` | `1662589333109` | `schedule.hot_water` off for 30 seconds | Turns hot water off unless disabled, already off, or holiday mode. |
| `HVAC: Hot Water On` | `1781974291399` | `select.hive_water_mode` changes to anything except `off` | Logs and starts `timer.hot_water_on` for 30 minutes. |
| `HVAC: Hot Water Off` | `1781974291400` | `select.hive_water_mode` becomes `off` | Logs and cancels `timer.hot_water_on`. |
| `HVAC: Hot Water Check` | `1781974497124` | `timer.hot_water_on` finishes | If `sensor.central_heating_pump_temperature` is below 40 C, sends a high-priority hot-water failure notification. |

## Scripts

| Script | Purpose |
|--------|---------|
| `script.set_central_heating_to_away_mode` | Turns off the heating schedule and sets Hive to heat at 7 C. |
| `script.set_central_heating_to_home_mode` | Runs the central-heating schedule check if Hive is not already heating. |
| `script.set_central_heating_to_off` | Sets Hive to heat at 7 C and logs schedule turn-off. |
| `script.check_and_run_central_heating` | Sends the wanted temperature to Hive unless it is already set, was changed by hand, or the heating is being boosted. The boiler safety lockout overrides both. Skipped while the conservatory door is open. |
| `script.hvac_turn_off_heater_schedule` | Logs that the heater schedule is being turned off. |
| `script.check_and_run_hot_water` | Calls hot-water on or off script depending on `schedule.hot_water`. |
| `script.set_hot_water_to_off` | Sets `select.hive_water_mode` to `off`, or notifies if Hive water mode is unavailable. |
| `script.set_how_water_to_on` | Sets `select.hive_water_mode` to `heat`, or notifies if Hive water mode is unavailable. |

Power-user note: `set_how_water_to_on` is the actual script entity name in YAML, including the `how` typo.

## Central Heating Schedule

`schedule.central_heating` stores the target temperature on each slot. Weekday mornings start at 06:30, Saturday/Sunday at 07:30. `schedule.central_heating_day_off` holds the Saturday times for weekdays off.

`sensor.central_heating_wanted_temperature` uses the first rule that applies:

1. Boiler safety lockout, conservatory door open for 2 minutes, or `Holiday` mode: 7 C.
2. The active schedule slot. On a weekday when `binary_sensor.central_heating_day_off` is on, this is the day off schedule.
3. Stay on, until `input_datetime.central_heating_stay_on_until`: 22 C. Times before 12:00 mean after midnight.
4. Otherwise 7 C.

`binary_sensor.central_heating_day_off` is on when `binary_sensor.workday_sensor` is off, or when `calendar.tsang_children` has an all-day event today whose title contains "half term", "holiday", "occasional day" or "inset".

`input_number.central_heating_confirmed_temperature` holds the last wanted temperature Hive reported back. If the thermostat differs from the wanted temperature after that, it was changed by hand. If it was never reported back, the command was missed and is sent again.

## History Sensors

| Group | Sensors |
|-------|---------|
| Heating duration | Today, last 24 hours, yesterday, this week, last week, this month, last month. |
| Hot-water duration | Today, last 24 hours, yesterday, this week, this month. |

Heating history uses `sensor.thermostat_action == heating`. Hot-water history uses `sensor.hive_running_state_water == heat`.

## Troubleshooting

| Issue | Check |
|-------|-------|
| Heating schedule ignored | `sensor.central_heating_wanted_temperature`, `binary_sensor.central_heating_changed_by_hand`, `input_boolean.enable_central_heating_automations` and `input_select.home_mode`. |
| Wrong times on a day off | `binary_sensor.central_heating_day_off` and the title of the all-day calendar event. |
| Heating target not updating | `sensor.central_heating_wanted_temperature`, `input_number.central_heating_confirmed_temperature` and `climate.hive_climate` state. |
| Heating and hot water stay off | `input_boolean.boiler_safety_lockout`. A carbon monoxide alarm turns it on and only a person turns it off. |
| Hot water does not turn on | `input_boolean.enable_hot_water_automations`, `schedule.hot_water`, `select.hive_water_mode`, and Eddi cutoff comparison. |
| Hot-water failure alert | `sensor.central_heating_pump_temperature` after the 30-minute timer. |
| Hive offline alerts | `climate.hive_climate` availability and Hive local thermostat integration. |

## Related Documentation

| Document | Purpose |
|----------|---------|
| [HVAC overview](README.md) | Folder-level heating, Eddi, and TRV overview. |
| [Eddi](eddi_README.md) | Solar diverter decisions that can skip boiler hot-water runs. |
| [TRV coordination](hvac_README.md) | Radiator target and below-target logic. |

*Last updated: 2026-12-31*
