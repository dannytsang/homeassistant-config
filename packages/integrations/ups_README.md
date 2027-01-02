[<- Back to Integrations README](README.md) · [Packages README](../README.md) · [Main README](../../README.md)

# UPS Monitoring

This package logs unavailable UPS sensors, reports UPS alarms and status problems, warns when battery runtime reaches five minutes or less while discharging, and estimates UPS power in watts.

Home Assistant reference: <https://www.home-assistant.io/integrations/nut/>

## Quick Summary

| Area | What Happens |
|------|--------------|
| Availability | One automation logs when any of six UPS status sensors becomes `unavailable`. |
| Low runtime alerts | Three automations notify Danny and Terina when selected UPS runtime sensors fall below 301 seconds while on battery. |
| Alarm alerts | One automation notifies Danny when any of the six NUT UPS alarm sensors reports an alarm. |
| Status alerts | One automation notifies Danny of on battery, forced shutdown, output off, overload, bypass and replace battery. |
| Power sensors | Six template sensors estimate UPS output power in watts. |
| Notifications | The alarm and status automations and the three low-runtime automations send direct notifications. |

## Package Contents

| File | Purpose | Contents |
|------|---------|----------|
| `ups.yaml` | UPS alerting and calculated power sensors | 6 automations, 6 template sensors |

## Enable runtime warnings

In **Settings → Devices & services → Entities**, filter by **Disabled** and search for `ups_battery_runtime`. Select the three NUT sensors listed in the table below and choose **Enable selected**. Check that each reports seconds.

Only a runtime reading crossing below 301 seconds triggers a warning. The corresponding raw status must include `OB` at that point. Power loss, charging and recovery alone do not trigger notifications.

## Automations

| Automation | ID | Trigger | Condition | Result |
|------------|----|---------|-----------|--------|
| `UPS: Status Change` | `1591963855737` | Any monitored status entity changes to `unavailable` | None | Writes the UPS name and triggering state to the home log at normal level. |
| `UPS: Status Alert` | `1798855200000` | A status sensor changes, or Home Assistant starts | The status gains `OB`, `FSD`, `OFF`, `OVER`, `BYPASS`, or `RB` without `ALARM` | Direct notification to Danny, including during quiet hours. |
| `UPS: Alarm Active` | `1798850400000` | An alarm sensor changes to an alarm, or Home Assistant starts (checked after 2 minutes) | An alarm is active | Direct notification to Danny, including during quiet hours. Run it manually to report all active alarms. |
| `Living Room: UPS Below 5 Minutes Run time` | `1590564595890` | `sensor.lounge_ups_battery_runtime` below `301` | `sensor.lounge_ups_status_data` includes `OB` | Direct notification to Danny and Terina. |
| `Office: Server UPS On Battery With Less Than 5 Minutes` | `1591705795121` | `sensor.server_ups_battery_runtime` below `301` | `sensor.server_ups_status_data` includes `OB` | Direct notification to Danny and Terina. |
| `Office: Computer UPS On Battery With Less Than 5 Minutes` | `1613246359438` | `sensor.computer_ups_battery_runtime` below `301` | `sensor.computer_ups_status_data` includes `OB` | Direct notification to Danny and Terina. |

## Monitored Status Entities

| UPS | Status Entity |
|-----|---------------|
| Living Room | `sensor.lounge_ups_status_data` |
| Kitchen | `sensor.kitchen_ups_status_data` |
| Computer | `sensor.computer_ups_status_data` |
| Server | `sensor.server_ups_status_data` |
| 3D Printer | `sensor.threedprinterups_status_data` |
| Family Computer | `sensor.familycomputerups_status_data` |

## Alarm Sensors

`sensor.living_room_lounge_ups_alarms`, `sensor.kitchen_kitchen_ups_alarms`, `sensor.office_server_ups_alarms`, `sensor.office_computer_ups_alarms`, `sensor.conservatory_threedprinter_alarms` and `sensor.living_room_familycomputerups_alarms`. Add any new NUT UPS to both lists in the automation.

## Template Sensors

All six sensors use `device_class: power`, `unit_of_measurement: W`, and `state_class: measurement`. They return `0` unless the configured status check is `OL` or `OL CHRG`.

| Sensor | Status Check | Load Entity | Nominal Power Source |
|--------|--------------|-------------|----------------------|
| `sensor.3d_printer_ups_power` | `sensor.threedprinterups_status_data` | `sensor.threedprinterups_load` | Hard-coded `405` W. |
| `sensor.family_computer_ups_power` | `sensor.familycomputerups_status_data` | `sensor.familycomputerups_load` | `sensor.familycomputerups_nominal_real_power`. |
| `sensor.kitchen_ups_power` | `sensor.kitchen_ups_status_data` | `sensor.kitchen_ups_load` | `sensor.kitchen_ups_nominal_real_power`. |
| `sensor.living_room_ups_power` | `sensor.lounge_ups_status_data` | `sensor.lounge_ups_load` | `sensor.lounge_ups_nominal_real_power`. |
| `sensor.office_ups_power` | `sensor.computer_ups_status_data` | `sensor.computer_ups_load` | `sensor.computer_ups_nominal_real_power`. |
| `sensor.server_ups_power` | `sensor.server_ups_status_data` | `sensor.server_ups_load` | `sensor.server_ups_nominal_real_power`. |

## Troubleshooting

| Symptom | Check |
|---------|-------|
| No availability entry | Check the status sensor changed to `unavailable` and the home log accepts normal messages. |
| No runtime warning | Check the sensor is enabled, its units are seconds, the discharge condition matched at the crossing, and direct notifications are allowed. |
| Power sensor is `0 W` while UPS has load | Confirm the status entity used by that specific template is `OL` or `OL CHRG`. |
