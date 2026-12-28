[<- Back to Integrations README](README.md) · [Packages README](../README.md) · [Main README](../../README.md)

# Water Leak Detection Package Documentation

The water package combines moisture sensors into one whole-house leak signal. When a sensor reports wet, the package logs the affected locations and requests a critical direct notification. When the leak signal stays off for a minute, it sends an ordinary all-clear notification and log entry.

| File | Purpose | Contents |
|------|---------|----------|
| `water.yaml` | Whole-house leak aggregation and alerts | 1 template binary sensor, 2 automations |

## Quick Summary

| Area | What Happens |
|------|--------------|
| Leak aggregation | `binary_sensor.house_leak_detected` turns `on` when a moisture-class binary sensor reports wet. It excludes itself and the Ecowitt rain sensor (`binary_sensor.gw2000a_rain_state_piezo`). |
| Location list | The sensor's `locations` attribute lists the friendly names of wet sensors using the same exclusions. |
| Leak alert | A leak is logged and requests critical delivery even during quiet hours. The direct notification switch and individual platform preferences still apply. |
| Leak cleared | Once the aggregate sensor stays `off` for 1 minute after a leak alert, the package logs and sends a resolved notification. |

## Leak Flow

```mermaid
flowchart TD
    Moisture[Monitored moisture sensors] --> Template[binary_sensor.house_leak_detected]
    Template -->|on| Alert[Water: Critical Leak Alert]
    Alert --> Log[send_to_home_log with locations]
    Alert --> Notify[send_direct_notification with critical priority and quiet hours override]

    Template -->|off for 1 minute after an alert| Clear[Water: Leak Cleared]
    Clear --> ClearLog[send_to_home_log all resolved]
    Clear --> ClearNotify[send_direct_notification all dry]
```

## Entities

| Entity | Type | Purpose |
|--------|------|---------|
| `binary_sensor.house_leak_detected` | Template binary sensor | Whole-house leak sensor. It is `on` when at least one monitored sensor is wet. |

### `locations` Attribute

If it is raining while a leak detector is wet, `locations` lists only the wet leak detectors. Once they are dry, the one-minute all-clear timer can run even if rain continues.

Example output shape:

```text
['Kitchen Leak Sensor', 'Utility Room Leak Sensor']
```

## Automations

| Automation | Trigger | Result |
|------------|---------|--------|
| `Water: Critical Leak Alert` | `binary_sensor.house_leak_detected` changes to `on` | Logs the locations and calls `script.send_direct_notification` with `priority: critical` and `suppress_if_quiet: false`. |
| `Water: Leak Cleared` | `binary_sensor.house_leak_detected` changes to `off` for 1 minute, and a leak alert has gone out since the last all-clear | Logs that all leaks are resolved and sends `✅ Water Leak Resolved`. |

## Power-User Notes

| Detail | Current YAML Behavior |
|--------|-----------------------|
| Sensor discovery | New moisture-class sensors are picked up automatically without editing this package. |
| Alert recipients | The critical alert targets Danny, Terina, Leo and Ashlee through their preferred platforms. Select Mobile for critical sounds on a phone or tablet. The all-clear uses the shared script's default recipients. |
| Actions | Logging and notification actions run in parallel for both alert and clear paths. |
| Clear debounce | The all-clear waits 1 minute to avoid a false resolution from a briefly bouncing sensor. |
| Reloads | A reload or restart moves the aggregate sensor from `unavailable` to `off`. The all-clear compares the `last_triggered` times of the two automations, so this sends nothing unless an alert is still waiting for its all-clear. |
| Mode | Both automations use `mode: single`. |

## Troubleshooting

| Symptom | Check |
|---------|-------|
| Leak sensor is wet but aggregate sensor is off | Confirm the source entity has `device_class: moisture` and state `on`. |
| Alert does not list a location | Check the source sensor's `friendly_name`; the template uses friendly names for `locations`. |
| No critical notification arrives | Check the direct notification switch, the person's Mobile preference and the device permissions in the [messaging guide](messaging/README.md#critical-mobile-alerts). |
| All-clear did not send | Confirm `binary_sensor.house_leak_detected` stayed `off` continuously for 1 minute, and that `Water: Critical Leak Alert` last triggered after `Water: Leak Cleared`. |
