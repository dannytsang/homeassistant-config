[<- Back to Packages README](README.md) · [Main README](../README.md)

# Smoke Alarms

The [kitchen detector](rooms/kitchen/README.md) and the three [Nest Protect smoke detectors](integrations/smoke_alarm_README.md) share an alert script. Each activation requests a critical household notification and an Alexa announcement immediately. One timer repeats the alerts every minute while smoke is reported. Carbon monoxide alerts remain in the Nest Protect package.

---

## Contents

- [Automations](#automations)
- [Scripts](#scripts)
- [Detection Flow](#detection-flow)
- [Camera coverage](#camera-snapshot-mapping)

---

## Automations

### `Timer: Check Smoke Alarms Complete`

| Property | Value |
|---|---|
| ID | `1757836826542` |
| Trigger | `timer.check_smoke_alarms` finishes or Home Assistant starts |
| Condition | On startup, check only if the timer is idle. |
| Action | Calls `script.check_smoke_alarms` |
| Mode | Single |

The startup check can resume reminders for an active detector after a restart. It skips a duplicate check if a detector has already started the timer.

---

## Scripts

### `script.check_smoke_alarms`

**Alias:** Check Smoke Alarms
**Mode:** `queued` with up to ten runs. The short queue lets detectors share a timer without dropping simultaneous activations. Notification delivery, announcements and camera work run in separate scripts.

Each detector passes its own `alarm_entity` for an immediate alert. Timer and startup checks omit that field and collect all active rooms. The script checks the four named detectors directly and also includes active smoke sensors in `binary_sensor.smoke_alarms`. A group member needs its own activation automation to start the loop immediately.

For each alert, the script starts four independent actions in parallel.

1. Start the one-minute timer if idle. Further activations leave the current deadline intact.
2. Request a critical notification for Danny, Terina, Leo and Ashlee with quiet hours bypassed. The direct notification switch, platform preferences and [mobile device permissions](integrations/messaging/README.md#critical-mobile-alerts) still apply.
3. Announce the affected rooms via Alexa, including during quiet hours.
4. Ask the image script to capture and assess each affected room with a mapped camera.

When no sensor reports `on`, the check ends without sending a reminder or starting another timer.

### `script.analyse_smoke_alarm_image`

Runs independently (`parallel`, up to 8 concurrent assessments) using LLM Vision's existing driveway provider and `qwen4-35b-a3b-abliterated` model. Each run takes a new snapshot unless the caller provides `file_path`. For the first kitchen alert, the script also shares that snapshot through the existing home-log attachment route for Danny, Terina and Leo. Reminders omit the attachment. CO-only triggers do not request image analysis.

The prompt asks for visible threats, evidence-supported possible false-positive causes, and uncertainty. A high-priority household follow-up contains the assessment, or an unavailable message if inference fails or returns no text. It never clears an alarm, suppresses alerts, or changes heating safety actions. Analysis runs independently so inference failures or latency cannot delay the existing safety response. Snapshot failures appear in the script trace.

Image assessment requires LLM Vision, its configured Ollama provider and access to the snapshot files. Verify that the selected model supports images. After deployment, inspect script traces and confirm image input and follow-up delivery. A camera image cannot establish that an alarm is false or detect CO.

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
    A[Detector turns on] --> F[Dispatch alerts in parallel]
    F --> G[Alexa announcement]
    F --> H[Critical household notification]
    F --> I[Start one-minute timer if idle]
    F --> E[Background snapshot and assessment]
    I --> J[Timer expires]
    J --> C{Any detector reporting smoke?}
    B[Startup with idle timer] --> C
    C -->|Yes| F
    C -->|No| L[Stop repeating]
```

---

## Dependencies

| Entity | Purpose |
|---|---|
| `binary_sensor.smoke_alarms` | Additional group members to check alongside the four configured smoke detectors |
| `timer.check_smoke_alarms` | 1-minute repeat timer |
| `input_text.camera_external_folder_path` | Root path for snapshot storage |
| `script.alexa_announce` | Household Alexa announcement |
| `script.send_direct_notification` | Critical alert through each recipient's preferred channels |
| `script.send_home_log_with_local_attachments` | Initial kitchen snapshot |
| `llmvision.image_analyzer` | Ollama image analysis via the existing driveway provider |
