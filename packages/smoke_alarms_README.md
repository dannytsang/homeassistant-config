[<- Back to Packages README](README.md) · [Main README](../README.md)

# Smoke Alarms

*Reviewed against YAML: 2026-12-06*

Central smoke and CO alarm coordination. This package complements the Nest Protect integration at `packages/integrations/smoke_alarm.yaml`, which handles the physical device integration. This package implements the response logic: capturing camera evidence, notifying occupants via Alexa and mobile push, and repeating alerts until the condition clears.

---

## Contents

- [Automations](#automations)
- [Scripts](#scripts)
- [Detection Flow](#detection-flow)
- [Camera Coverage](#camera-coverage)

---

## Automations

### `Timer: Check Smoke Alarms Complete`

| Property | Value |
|---|---|
| ID | `1757836826542` |
| Trigger | `timer.check_smoke_alarms` finishes (`timer.finished` event) |
| Condition | None |
| Action | Calls `script.check_smoke_alarms` |
| Mode | Single |

This automation forms the repeat loop: the script starts the timer, and when the timer finishes this automation calls the script again. The script itself checks the aggregate alarm state before repeating notifications.

---

## Scripts

### `script.check_smoke_alarms`

**Alias:** Check Smoke Alarms
**Mode:** `single`

The core response script. It iterates over every entity listed in `binary_sensor.smoke_alarms` and for each one:

1. For every active sensor with camera coverage, takes a timestamped camera snapshot.
2. Saves each image under `input_text.camera_external_folder_path` in the location's subdirectory and starts image analysis without waiting for it to finish.
3. If sensors remain active, announces affected areas via Alexa and sends high-priority household notifications in parallel, then starts the 1-minute repeat timer.
4. If no sensors are active, does not restart the timer.

### `script.analyse_smoke_alarm_image`

Runs independently (`parallel`, up to 8 concurrent assessments) using LLM Vision's existing driveway provider and `qwen3.8:27b` model. Confirm that provider is the intended Ollama configuration and that the model supports images in the live instance. Initial kitchen alarms pass their existing snapshot; initial Nest Protect smoke alarms capture the matching room camera. Repeat checks pass each newly captured image. CO-only triggers retain their existing response and do not request image analysis.

The prompt asks for visible threats, evidence-supported possible false-positive causes, and uncertainty. A high-priority household follow-up contains the assessment, or an unavailable message if inference fails or returns no text. It never clears an alarm, suppresses alerts, or changes heating safety actions. Analysis runs independently so inference failures or latency cannot delay the existing safety response. Snapshot failures appear in the script trace.

Requires the LLM Vision integration, its configured Ollama provider, and access to the snapshot files. Verify configuration before reloading; after deployment inspect script traces and confirm image input and follow-up delivery. No camera image can establish that an alarm is false or detect CO.

#### Camera Snapshot Mapping

| Smoke sensor | Camera | Subdirectory |
|---|---|---|
| `binary_sensor.kitchen_smoke_alarm_smoke` | `camera.kitchen_high_resolution_channel` | `kitchen/` |
| `binary_sensor.nest_protect_living_room_smoke_status` | `camera.living_room_high_resolution_channel` | `lounge/` |
| `binary_sensor.nest_protect_office_smoke_status` | `camera.office_high_resolution_channel` | `office/` |
| `binary_sensor.nest_protect_upstairs_smoke_status` | `camera.stairs_high_resolution_channel` | `stairs/` |

Snapshot filenames use the format `YYYY-MM-DD HH.MM.SS.jpg`.

---

## Detection Flow

```mermaid
flowchart TD
    A[Smoke/CO sensor triggers] --> B[binary_sensor.smoke_alarms ON]
    B --> C[script.check_smoke_alarms called]
    C --> D{Iterate each sensor\nin smoke_alarms group}
    D --> E[Take camera snapshot\nfor that location]
    E --> AI[Independent Ollama assessment and follow-up]
    E --> D
    D -->|All sensors processed| F[Parallel actions]
    F --> G[Alexa announces\naffected rooms]
    F --> H[Push notification\nhigh priority\nto all people]
    F --> I[Start timer.check_smoke_alarms\n1 minute]
    I --> J[Timer fires]
    J --> K[Automation: Timer Check\nSmoke Alarms Complete]
    K --> C
    C -->|No active sensor| L[Stop repeating]
```

> **Note:** The timer only restarts while a member of `binary_sensor.smoke_alarms` is active. It stops naturally after the next check once all members are clear.

---

## Dependencies

| Entity | Purpose |
|---|---|
| `binary_sensor.smoke_alarms` | Group sensor; `entity_id` attribute lists all member sensors |
| `timer.check_smoke_alarms` | 1-minute repeat timer |
| `input_text.camera_external_folder_path` | Root path for snapshot storage |
| `script.alexa_announce` | Household Alexa announcement |
| `script.send_direct_notification` | Mobile push to named people |
| `llmvision.image_analyzer` | Ollama image analysis via the existing driveway provider |
