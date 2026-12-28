[<- Back to Integrations README](README.md) · [Packages README](../README.md) · [Main README](../../README.md)

# UniFi Protect Package Documentation

The UniFi Protect package handles front-door doorbell events and selected camera event webhooks. Doorbell presses notify Danny and Terina, announce through Alexa, save a camera snapshot, and send it to the household through the home log. Camera event webhooks log personal vehicles, handle known-face events in Holiday mode, and process unknown-face snapshots when the shared key matches.

Integration reference: <https://www.home-assistant.io/integrations/unifiprotect/>

| File | Purpose | Contents |
|------|---------|----------|
| `unifi_protect.yaml` | Doorbell and camera event processing | 4 automations |

Doorbell smart detections (person, car, and face) are handled separately by `Porch: Smart Event Received` in [automations.yaml](../../automations.yaml).

## Quick Summary

| Area | What Happens |
|------|--------------|
| Doorbell | A doorbell event sends direct notifications to Danny and Terina, announces "Ding dong" on Alexa, saves a doorbell snapshot, and adds it to a home-log notification for Danny, Terina, Leo, and Ashlee. |
| Personal vehicles | Local webhook events are logged to the home log when UniFi Protect event automations are enabled. |
| Known faces | Local webhook events are accepted when enabled; in Holiday mode they send Danny a direct notification containing event details. |
| Unknown faces | Local webhook events require the enable helper and a matching key token; when not in Holiday mode, an image is downloaded and sent to the home log with a local attachment. |

## Event Flow

```mermaid
flowchart TD
    Doorbell[event.doorbell_doorbell changes] --> ValidState{From/to state not unavailable?}
    ValidState -->|Yes| DoorNotify[Notify Danny and Terina]
    ValidState -->|Yes| Alexa[Alexa announce Ding dong]
    ValidState -->|Yes| Snapshot[Save doorbell snapshot]
    Snapshot --> HomeLog[Home-log notification with local attachment]

    Vehicles[Webhook personal-vehicles] --> VehicleEnabled{Event automations enabled?}
    VehicleEnabled -->|No| Stop[Stop]
    VehicleEnabled -->|Yes| VehicleLog[Vehicle event home-log entry]

    Known[Webhook known-faces] --> KnownEnabled{Event automations enabled?}
    KnownEnabled -->|No| Stop
    KnownEnabled -->|Yes| KnownHoliday{Home mode Holiday?}
    KnownHoliday -->|Yes| KnownNotify[Notify Danny with event details]

    Unknown[Webhook unknown-faces] --> UnknownEnabled{Event automations enabled?}
    UnknownEnabled -->|No| Stop
    UnknownEnabled -->|Yes| KeyCheck{Unknown-face key matches?}
    KeyCheck -->|Yes| NotHoliday{Home mode not Holiday?}
    NotHoliday -->|Yes| Download[Download image via SFTPGo]
    Download --> Attachment[Home-log message with local attachment]
```

## User Controls

| Entity | Plain-English Purpose |
|--------|-----------------------|
| `input_boolean.enable_unifi_protect_events_automations` | Master switch for the webhook-based camera event automations. It does not gate the doorbell automation. |
| `input_select.home_mode` | Gates known-face notifications to `Holiday` mode and unknown-face attachment handling to non-`Holiday` mode. |

## Entities And Helpers Used

| Entity | Purpose |
|--------|---------|
| `event.doorbell_doorbell` | Doorbell event source. |
| `camera.doorbell_high_resolution_channel` | Supplies the snapshot for the doorbell notification. |
| `input_text.camera_external_folder_path` | Base directory used for the saved doorbell snapshot. |
| `input_text.n8n_webhook_key` | Shared key used by the unknown-faces webhook. |
| `input_text.camera_external_folder_path` | Root destination path for downloaded unknown-face images. |
| `input_text.sftpgo_base_url` | SFTPGo base URL for snapshot download. |
| `input_text.sftpgo_unifi_share_id` | SFTPGo share ID. |
| `input_text.sftpgo_unifi_share_password` | SFTPGo share password. |

## Automations

| Automation | Trigger | Conditions | Result |
|------------|---------|------------|--------|
| `Unifi Protect: Doorbell Pressed` | `event.doorbell_doorbell` state changes | Previous and new states are not `unavailable` | Sends direct notifications and an Alexa announcement, then saves a snapshot and sends it through the home log to the household. |
| `Unifi Protect: Personal Vehicles` | Local-only `POST` webhook `personal-vehicles` | Event automations enabled | Logs trigger value and event ID. |
| `Unifi Protect: Known Faces` | Local-only `POST` webhook `known-faces` | Event automations enabled | If home mode is `Holiday`, sends Danny event details. Otherwise does nothing. |
| `Unifi Protect: Unknown Faces` | Local-only `POST` webhook `unknown-faces` | Event automations enabled; `trigger.json.key_token` equals `input_text.n8n_webhook_key` | If home mode is not `Holiday`, downloads the image and sends a home-log message with the attachment. Otherwise does nothing. |

## Unknown Faces Details

```mermaid
sequenceDiagram
    participant Webhook as unknown-faces webhook
    participant HA as Home Assistant
    participant SFTPGo as SFTPGo share
    participant Log as Home log

    Webhook->>HA: POST with key_token, camera_name, file_path, file_name
    HA->>HA: Check enable helper and key token
    HA->>HA: Continue only when home_mode is not Holiday
    HA->>SFTPGo: shell_command.download_unifi_image
    SFTPGo-->>HA: Snapshot saved to local destination path
    HA->>Log: send_home_log_with_local_attachments
```

| Variable | Source |
|----------|--------|
| `camera_name` | `trigger.json.camera_name`, defaulting to `unknown`. |
| `source_path` | `trigger.json.file_path + '/' + trigger.json.file_name`. |
| `file_path` | `input_text.camera_external_folder_path + '/' + camera_name + '/' + trigger.json.file_name`. |

## Power-User Notes

| Detail | Current YAML Behavior |
|--------|-----------------------|
| Webhook access | Webhook automations are `local_only: true` and accept `POST` only. |
| Unknown-face authentication | Only `unknown-faces` checks `trigger.json.key_token` against `input_text.n8n_webhook_key`. |
| Known-face message text | The current message text starts with "Unknown person" even though it is in the known-faces automation. |
| Unknown-face holiday handling | Unknown-face attachment handling runs when home mode is not `Holiday`; `Holiday` falls through to the default no-op branch. |
| Cleanup | The YAML has a TODO for deleting the image from SFTPGo after download; no delete action is currently active. |

## Troubleshooting

| Symptom | Check |
|---------|-------|
| Doorbell event ignored | Confirm the event did not transition from or to `unavailable`; those transitions are filtered out. |
| Camera webhooks do nothing | Confirm `input_boolean.enable_unifi_protect_events_automations` is `on`. |
| Unknown-face webhook ignored | Confirm the posted `key_token` exactly matches `input_text.n8n_webhook_key`. |
| Unknown-face image missing | Check `shell_command.download_unifi_image`, the SFTPGo helper values, and the resolved destination path in the automation trace. |
| Doorbell snapshot missing | Check the doorbell camera, `input_text.camera_external_folder_path`, and the resolved `delivery_image` value in the automation trace. |
