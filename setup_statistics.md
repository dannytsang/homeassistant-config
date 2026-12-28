# Home Assistant Setup Statistics & Analysis

Reviewed against YAML: 2026-12-28

## Overview

This Home Assistant configuration has **381 YAML-defined automations** in the repository: **378 in packages** and **3 UI automations** in `automations.yaml`, 2 of them deprecated. The package system is now the production source of truth, with room, integration, and root/global packages covering the current automations, scripts, scenes, sensors, helpers, MQTT entities, REST commands, shell commands, conversations, and intent scripts.

State counts are tracked separately in [statistics.md](statistics.md), because they come from the live Home Assistant state machine and include UI-created entities, integration-provided entities, disabled entities, and runtime-only entities that are not all represented in YAML.

---

## YAML Configuration Summary

| Metric | Count |
|--------|-------|
| Package YAML files | 71 |
| Package README files | 66 |
| Package automations | 378 |
| UI automations in `automations.yaml` | 3 (2 deprecated water leak automations and 1 doorbell delivery detection) |
| Package scripts | 132 |
| UI scripts in `scripts.yaml` | 4 |
| Package scenes | 65 |
| UI scenes in `scenes.yaml` | 2 |
| Package sensors | 86 |
| Package template blocks | 45 |
| Package groups | 15 |
| Package MQTT entries | 122 |
| REST commands | 3 |
| Shell commands | 2 |
| Conversation blocks | 1 |
| Intent scripts | 13 |

### Architecture Quality

Almost all production automations are organized in packages. `automations.yaml` holds three: two deprecated water leak automations, replaced by `packages/integrations/water.yaml`, and `Porch: Smart Event Received`, which uses LLM Vision to assess doorbell detections for deliveries.

---

## Automation Distribution

| Area | Automations | Notes |
|------|-------------|-------|
| Room packages | 215 | Physical-room behavior, lighting, blinds, appliance monitoring, presence, media, and local alerts |
| Integration packages | 126 | Energy, HVAC, messaging, safety, transport, infrastructure, weather, and service integrations |
| Root/global packages | 37 | Home modes, time routines, tracker/presence, HA lifecycle, shared safety helpers |
| UI file | 3 | Doorbell delivery detection, plus 2 deprecated water leak automations retained for reference |
| **Total YAML automations** | **381** | 378 package automations plus 3 UI automations |

---

## Room Package Breakdown

| Room/package | Automations | Other YAML features |
|--------------|-------------|---------------------|
| `rooms/attic.yaml` | 3 | Attic hatch lighting |
| `rooms/back_garden.yaml` | 3 | Garden and shed automation |
| `rooms/bathroom.yaml` | 11 | 1 script, 1 sensor |
| `rooms/bedroom/bedroom.yaml` | 24 | 5 scenes, 8 scripts, 5 sensors, 1 template block |
| `rooms/bedroom/awtrix_light.yaml` | 0 | 1 AWTRIX script |
| `rooms/bedroom/sleep_as_android.yaml` | 8 | 1 template block |
| `rooms/bedroom2.yaml` | 15 | 2 scenes, 1 script, 1 sensor, 1 template block |
| `rooms/bedroom3.yaml` | 10 | 1 script, 1 sensor, 1 template block |
| `rooms/conservatory/airer.yaml` | 2 | 1 script |
| `rooms/conservatory/conservatory.yaml` | 9 | 2 scenes, 1 script, 1 sensor |
| `rooms/conservatory/octoprint.yaml` | 7 | 3 scenes, 3 scripts |
| `rooms/front_garden.yaml` | 5 | — |
| `rooms/kitchen/kitchen.yaml` | 28 | 16 scenes, 6 scripts, 13 sensors, 6 template blocks |
| `rooms/kitchen/meater.yaml` | 2 | MEATER cook monitoring |
| `rooms/living_room/living_room.yaml` | 22 | 13 scenes, 4 scripts, 11 sensors, 1 template block |
| `rooms/office/office.yaml` | 27 | 8 scenes, 4 scripts, 9 sensors |
| `rooms/office/steam.yaml` | 2 | Steam-related office automation |
| `rooms/porch/porch.yaml` | 12 | 6 scenes, 5 scripts, 1 template block |
| `rooms/stairs/stairs.yaml` | 14 | 9 scenes |
| `rooms/utility.yaml` | 11 | 1 script, 5 sensors, 1 template block |

---

## Integration Package Breakdown

| Integration/package | Automations | Other YAML features |
|---------------------|-------------|---------------------|
| `integrations/alarm.yaml` | 8 | 5 scripts |
| `integrations/alexa.yaml` | 0 | 2 scripts |
| `integrations/bins.yaml` | 2 | 5 sensors, 1 template block |
| `integrations/calendar.yaml` | 3 | 2 scripts |
| `integrations/chromecast.yaml` | 1 | 1 script |
| `integrations/cleaning.yaml` | 3 | 1 REST command |
| `integrations/energy/ecoflow.yaml` | 11 | 10 scripts, 4 template blocks |
| `integrations/energy/energy.yaml` | 12 | 4 groups, 9 scripts, 4 template blocks |
| `integrations/energy/energy_conversations.yaml` | 0 | 1 conversation block, 13 intent scripts |
| `integrations/energy/octopus_energy.yaml` | 1 | — |
| `integrations/energy/predbat.yaml` | 2 | Battery optimization automations |
| `integrations/energy/solar_assistant.yaml` | 1 | 6 scripts, 12 sensors, 8 template blocks |
| `integrations/energy/solcast.yaml` | 1 | 1 script |
| `integrations/energy/zappi.yaml` | 6 | 1 script |
| `integrations/esphome.yaml` | 2 | ESPHome update and recovery automation |
| `integrations/git.yaml` | 1 | GitHub Actions deployment hook |
| `integrations/grocy.yaml` | 0 | 2 REST commands, 2 sensors |
| `integrations/hvac/eddi.yaml` | 4 | 4 scripts, 1 input number, 1 utility meter |
| `integrations/hvac/hive.yaml` | 10 | 1 schedule, 8 scripts, 12 sensors |
| `integrations/hvac/hvac.yaml` | 2 | 4 sensors, 7 template blocks |
| `integrations/lg.yaml` | 4 | LG appliance and TV monitoring |
| `integrations/messaging/callmebot.yaml` | 0 | 2 notify services, 1 script |
| `integrations/messaging/discord.yaml` | 0 | 3 scripts |
| `integrations/messaging/home_assistant_mobile.yaml` | 0 | 4 scripts |
| `integrations/messaging/message_callback.yaml` | 1 | Action callback handling |
| `integrations/messaging/notifications.yaml` | 0 | 10 shared notification scripts |
| `integrations/messaging/telegram.yaml` | 3 | 2 scripts |
| `integrations/n8n.yaml` | 0 | 1 shell command |
| `integrations/nuki.yaml` | 3 | 2 scripts |
| `integrations/opendisplay.yaml` | 2 | 1 script, 3 sensors |
| `integrations/owntracks.yaml` | 3 | OwnTracks location publishing |
| `integrations/paperless.yaml` | 1 | 1 sensor |
| `integrations/sftpgo.yaml` | 0 | 1 shell command |
| `integrations/smoke_alarm.yaml` | 6 | 1 script, 1 input boolean |
| `integrations/spotify.yaml` | 1 | Playback logging |
| `integrations/supervisor.yaml` | 12 | 1 script |
| `integrations/transport/google_travel.yaml` | 0 | 1 script, 2 template blocks |
| `integrations/transport/tesla.yaml` | 2 | 122 MQTT entries, 1 script, 2 template blocks |
| `integrations/unifi_protect.yaml` | 4 | Camera event processing |
| `integrations/ups.yaml` | 4 | 1 template block |
| `integrations/water.yaml` | 2 | 1 template block |
| `integrations/weather/carbon_intensity_uk.yaml` | 0 | 1 REST sensor/config block |
| `integrations/weather/ecowitt.yaml` | 2 | Ecowitt weather station automation |
| `integrations/weather/weather.yaml` | 5 | 1 REST sensor/config block |
| `integrations/zigbee.yaml` | 1 | Zigbee2MQTT monitoring |

---

## Root/Global Package Breakdown

| Package | Automations | Other YAML features |
|---------|-------------|---------------------|
| `home.yaml` | 9 | 1 scene, 7 scripts, 1 template block |
| `home_assistant.yaml` | 6 | 2 scripts, 1 template block |
| `shared_helpers.yaml` | 0 | 1 helper script |
| `smoke_alarms.yaml` | 1 | 2 scripts |
| `time.yaml` | 5 | 1 script |
| `tracker.yaml` | 16 | 11 groups, 6 scripts |

---

## Notable Current Features

1. **Energy management remains the flagship system**
   - EcoFlow, Solar Assistant, Octopus Energy, Predbat, Solcast, Zappi, and core energy packages work together for battery, solar, EV, tariff, and grid-aware behavior.

2. **Room packages are now broadly complete**
   - Living room, kitchen, porch, stairs, bedroom, office, conservatory, utility, front/back garden, bathroom, attic, and children bedroom packages all exist.

3. **Notification routing is script-centric**
   - The messaging packages mostly expose reusable scripts and callback handling rather than large numbers of channel-specific automations.

4. **Transport and weather are dedicated package groups**
   - Tesla/TeslaMate MQTT configuration, Google Travel helpers, weather forecasts, carbon intensity, and Ecowitt station logic are now documented package areas.

5. **Few UI automations remain**
   - `automations.yaml` contains two deprecated water leak automations, superseded by `packages/integrations/water.yaml`, and the active `Porch: Smart Event Received` delivery detection.

---

## Documentation Currency Notes

- `packages/README.md`, `packages/rooms/README.md`, and `packages/integrations/README.md` are the navigation entry points for package documentation and were reconciled with YAML in this review.
- Detailed package READMEs remain useful for behavior and entity references, but count totals should be regenerated from YAML when accuracy matters.
- Live entity totals in `statistics.md` are separate from YAML package counts and should be refreshed from Developer Tools using the template included in that file.
