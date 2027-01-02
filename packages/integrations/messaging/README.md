[<- Back to Integrations README](../README.md) · [Packages README](../../README.md) · [Main README](../../../README.md)

# Messaging Package Documentation

The messaging package is the home's notification hub. Automations call a small set of send scripts, and those scripts decide whether to write to the home log, send a direct message, attach an image or URL, or show action buttons on a phone. The package supports Discord, Telegram, WhatsApp through CallMeBot, Home Assistant mobile app notifications, and HASS Agent desktop notifications.

This documentation covers every YAML file in this folder:

| File | Purpose | Contents |
|------|---------|----------|
| `notifications.yaml` | Main notification orchestration | 9 scripts |
| `home_assistant_mobile.yaml` | Home Assistant mobile app delivery | 4 scripts |
| `discord.yaml` | Discord delivery | 3 scripts |
| `telegram.yaml` | Telegram inbound events and Telegram delivery | 3 automations, 2 scripts |
| `callmebot.yaml` | WhatsApp delivery through CallMeBot | 2 REST notify services, 1 script |
| `message_callback.yaml` | Mobile action-button callback routing | 1 automation |
| `light_signals.yaml` | Ranks the RGB light signals and shows them | 1 automation, 2 template sensors |

## Quick Summary

For non-technical users, the important behavior is:

| Area | What Happens |
|------|--------------|
| Home log | `script.send_to_home_log` writes household status messages to the configured Discord home-log channels when the log level allows it. |
| Direct messages | `script.send_direct_notification` sends person-targeted alerts through each person's configured preferred platforms. |
| Quiet-time filtering | Routine direct texts can be sent from 07:30 until children's bedtime. Urgent messages and explicit overrides can also pass during quiet hours. |
| Attachments | Dedicated scripts send local files or URL/image attachments to home-log channels or direct recipients. |
| Action buttons | Two-button and three-button notification scripts send tappable actions to mobile and Telegram recipients. Mobile app responses are handled by one callback router. |
| WhatsApp | CallMeBot REST notify services send WhatsApp messages for Danny and Terina. |

## How Messaging Decides What To Do

```mermaid
flowchart TB
    Caller[Automation or script] --> Send{Which send script?}
    Send --> HomeLog[send_to_home_log]
    Send --> Direct[send_direct_notification]
    Send --> Url[send_direct_notification_with_url]
    Send --> Attach[send_home_log_with_local_attachments]
    Send --> Actionable[send_actionable_notification_with_2_or_3_buttons]

    HomeLog --> LogLevel{home_log_level not Off and level matches?}
    LogLevel -->|Yes| HomePlatforms[Discord home log]
    LogLevel -->|No| SkipLog[No home-log delivery]

    Direct --> QuietGate{Quiet-time conditions allow delivery?}
    Url --> QuietGate
    Attach --> AttachmentHomeLog[Discord home log attachments]
    Attach --> AttachmentPeople{people supplied and direct notifications enabled?}

    QuietGate -->|Yes| Preferred[Resolve preferred platforms from input_text.direct_message_list]
    QuietGate -->|No| SkipDirect[No direct delivery]
    Preferred --> Discord[Discord direct channel]
    Preferred --> Mobile[Home Assistant mobile app]
    Preferred --> Telegram[Telegram]
    Preferred --> WhatsApp[WhatsApp]

    AttachmentPeople -->|Yes| Preferred
    AttachmentPeople -->|No| SkipDirect
    Actionable --> Mobile
    Actionable --> Telegram
    Mobile --> Callback[message_callback.yaml action router]
```

## Main Files

```mermaid
flowchart LR
    subgraph MessagingFolder[packages/integrations/messaging]
        Notifications[notifications.yaml]
        Mobile[home_assistant_mobile.yaml]
        Discord[discord.yaml]
        Telegram[telegram.yaml]
        WhatsApp[callmebot.yaml]
        Callback[message_callback.yaml]
        Signals[light_signals.yaml]
        Readme[README.md]
    end

    Notifications --> Orchestration[Home log, direct messages, attachments, actionables]
    Mobile --> MobileDelivery[Per-person mobile delivery]
    Discord --> DiscordDelivery[Discord notify services]
    Telegram --> TelegramDelivery[Telegram bot events and messages]
    WhatsApp --> CallMeBot[CallMeBot REST notify services]
    Callback --> Actions[Mobile notification action handling]
    Signals --> Ranking[Ranked light signals]
    Readme --> Reference[User and power-user reference]
```

### `notifications.yaml`

This is the primary API used by other packages.

| Script | Summary |
|--------|---------|
| `script.send_to_home_log` | Sends text to configured home-log platforms if `input_select.home_log_level` allows it. |
| `script.send_direct_notification` | Sends a text direct notification to selected people or, by default, Danny, Terina, Leo, and Ashlee. |
| `script.send_direct_notification_with_url` | Sends a direct notification with a URL, routed by preferred platform where supported. |
| `script.send_home_log_with_local_attachments` | Sends a local file attachment to Discord home-log channels, and optionally to direct recipients. |
| `script.send_home_log_with_url` | Sends a URL attachment to Discord home-log channels. |
| `script.send_actionable_notification_with_2_buttons` | Sends two buttons on mobile and the message as text on Telegram, according to recipient preferences. |
| `script.send_actionable_notification_with_3_buttons` | Sends a three-button notification to preferred mobile and Telegram recipients. |
| `script.post_to_hass_agent` | Sends a desktop notification to a supplied HASS Agent notify service. |
| `script.announce_delayed_notifications` | Reads pending todo notifications, sends Danny a delayed announcement, and optionally completes the todo items. |

Power-user note: `send_direct_notification` logs to the home log only when its quiet-time gate passes. `send_direct_notification_with_url` logs before its quiet-time/direct-notification gate.

### `home_assistant_mobile.yaml`

This file contains platform-specific scripts for Home Assistant mobile app notification services.

| Script | Summary |
|--------|---------|
| `script.post_home_assistant_direct_notification` | Sends mobile app notifications by person and requests platform-specific sounds for critical alerts. |
| `script.post_to_home_assistant_with_url_attachment` | Sends audio, image, video, or web URL notifications by person. |
| `script.post_actionable_notification_to_home_assistant_with_2_buttons` | Sends two-action mobile notifications directly. |
| `script.post_actionable_notification_to_home_assistant_with_3_buttons` | Sends three-action mobile notifications directly. |

The table below describes ordinary mobile delivery. Critical alerts use the device mapping in the next section.

| Person | Mobile Delivery In YAML |
|--------|-------------------------|
| `person.danny` | `notify.mobile_app_top_dog` |
| `person.terina` | `notify.mobile_app_terina_pixel_11_pro` |
| `person.leo` | `notify.mobile_app_ipad_air_4th_generation_6730` |
| `person.ashlee` | `notify.send_message` with target `notify.ashlee_s_ipad` in mobile platform scripts. See the two-button delivery details below. |
| No person match | Defaults usually send to Danny, Terina, and Leo mobile devices. |

### Critical mobile alerts

`script.send_direct_notification` passes the priority to the mobile script for each recipient who selected Mobile. Only `priority: critical` requests a critical sound. Quiet hours still apply to routine messages and the master switch controls all direct sends.

The critical branch looks up the Companion App's registered device name using the notify entity and sends one alert per selected person. Danny and Terina use `notify.top_dog` and `notify.terina_pixel_11_pro`. Leo and Ashlee use `notify.leos_ipad` and `notify.ashlee_s_ipad`. Update the mapping when replacing a device.

- Android uses the `alarm_stream` channel with high priority, zero TTL and maximum importance. Check alarm volume and allow the channel through Do Not Disturb.
- iOS and iPadOS request the default critical sound at full volume. Allow Critical Alerts for the Home Assistant app on each device.

See the [Companion App guide to critical notifications](https://companion.home-assistant.io/docs/notifications/critical-notifications/) for device settings.

### `discord.yaml`

Discord has three delivery scripts and no inbound automations in this folder.

| Script | Summary |
|--------|---------|
| `script.post_discord_notification` | Sends text to `notify.home_assistant`, with optional title and user mention text. |
| `script.post_to_discord_with_url_attachment` | Sends a Discord embed with a URL image through `notify.home_assistant`. |
| `script.post_to_discord_with_local_attachments` | Sends one local image attachment through `notify.home_assistant`. |

### `telegram.yaml`

Telegram handles inbound bot events as well as direct outbound messages.

| Type | Name | What It Does |
|------|------|--------------|
| Automation | `Telegram: Event Received` | Logs `telegram_command` events. The `get_camera` command currently logs the requested camera argument. |
| Automation | `Telegram: Message Received` | Logs `telegram_text` events and sends text to a conversation agent, with a fallback agent on errors. |
| Automation | `Telegram: Callback Received` | Logs `telegram_callback` event data. |
| Script | `script.post_telegram_direct_notification` | Sends a Telegram message to Danny's configured chat ID. |
| Script | `script.post_to_telegram_home_log_with_local_attachments` | Sends a photo/file path to Danny's configured Telegram chat. |

Telegram delivery uses `input_text.telegram_config_id` and `input_text.dannys_telegram_chat_id` for script-based sends. The inbound text automation has a hard-coded `config_entry_id` in its response actions.

### `callmebot.yaml`

This file defines two REST notify services and one wrapper script.

| Object | Name | What It Does |
|--------|------|--------------|
| Notify service | `Danny's WhatsApp` | Sends WhatsApp messages through CallMeBot using Danny's secret phone number and API key. |
| Notify service | `Terina's WhatsApp` | Sends WhatsApp messages through CallMeBot using Terina's secret phone number and API key. |
| Script | `script.post_whatsapp_direct_notification` | Sends to Danny, Terina, or Danny by default based on the `people` field. |

### `message_callback.yaml`

This file contains one automation, `Mobile Notification Action Router`, that listens for `mobile_app_notification_action` events.

| Action Name | Result |
|-------------|--------|
| `set_bedroom_blinds_30` | Logs the event and sets `cover.bedroom_blinds` to position 30 if currently above 30. |
| `server_fan_off` | Logs the event and turns off `switch.server_fan`. |
| `switch_on_office_fan` | Logs the event and turns on `fan.office_ceiling_fan` using `fan.turn_on`. |
| `switch_on_fridge` | Logs the event and turns on the utility fridge plug, `switch.utility_fridge`. |
| `switch_on_fridge_freezer` | Logs the event and turns on `switch.ecoflow_kitchen_plug`. |
| `switch_on_freezer` | Logs the event and turns on `switch.freezer`. |
| `guest_mode_arm_alarm_and_turn_off_devices` | Logs the event, arms away mode, locks the front door, and runs `script.everybody_leave_home`. |
| `guest_mode_arm_alarm_away` | In Guest mode only, logs the event, arms away mode, and locks the front door. |
| `guest_mode_turn_off_devices` | Logs the event and runs `script.everybody_leave_home`. |
| `switch_off_alarm` | Logs the event and runs `script.set_alarm_to_disarmed_mode`. |
| `switch_off_attic_lights` | Logs the event and turns off `light.attic`. |
| `update_home_assistant` | Logs the event and installs `update.home_assistant_core_update` with backup. |
| `zappi_stop` | Logs the event and sets `select.zappi_myenergi_zappi_charge_mode` to `Stopped`. |

### `light_signals.yaml`

Works out what the RGB signal lights should show, and shows it. `Light Signals: Show Active Signals` is the only automation that switches `light.kitchen_cooker_rgb` and `light.kitchen_table_rgb`, and the only one that puts signals on `light.stairs_ambient`.

| Entity | Summary |
|--------|---------|
| `sensor.active_light_signals` | Comma-separated list of the signals that are true now, most important first, or `none`. The order is `fire`, `carbon_monoxide`, `intruder`, `water_leak`, `front_door_open`, `grid_power`. |
| `binary_sensor.grid_power_in_use` | On when the house has drawn more than 100 W from the grid for a minute while the battery has charge to give and the inverter isn't in `Battery first` mode. Turns off after a minute without this. |

| Signal | Look | Lights |
|--------|------|--------|
| `fire` | Flashing red | Stairs, kitchen and main bedroom |
| `carbon_monoxide` | Flashing yellow | Stairs, kitchen and main bedroom |
| `intruder` | Flashing purple. When dark and someone is home, the stairs and kitchen alternate purple and white while the bedroom stays dim purple. When dark and nobody is home, all flash at 10%. | Stairs, kitchen and main bedroom |
| `water_leak` | Flashing cyan | Stairs, kitchen and main bedroom |
| `front_door_open` | Steady blue | Stairs and kitchen |
| `grid_power` | Steady pink | Kitchen |

Emergencies take turns when several are active, and hide the front door and grid power signals. The bedroom lights are saved first and restored afterwards, or set to warm white if a restart lost the saved state.

To test fire safely, set `binary_sensor.smoke_alarms` to `on` in Developer Tools. Do not fake a single detector: that alerts everyone and turns the heating off.

## Everyday Behavior

### Home Log

`script.send_to_home_log` is the standard way to record household events.

```mermaid
flowchart TD
    Call[send_to_home_log] --> Enabled{input_select.home_log_level is not Off?}
    Enabled -->|No| Drop[Do not post]
    Enabled -->|Yes| Level{log_level unset or equals current level?}
    Level -->|No| Drop
    Level -->|Yes| Platforms{Configured home_log_platforms}
    Platforms -->|Contains Discord| Discord[script.post_discord_notification]
```

| Input | Used For |
|-------|----------|
| `message` | Message body. Required. |
| `title` | Optional heading. |
| `log_level` | Optional `Normal` or `Debug`; defaults to `Debug`. |

The YAML compares the requested `log_level` with `input_select.home_log_level` by equality rather than by severity ordering.

### Direct Notifications

`script.send_direct_notification` is the main person-targeted text alert script.

```mermaid
flowchart TD
    Call[send_direct_notification] --> Defaults[Set priority, suppress_if_quiet, and default people]
    Defaults --> Allow{Outside quiet hours or a bypass applies?}
    Allow -->|No| Stop[Skip direct delivery]
    Allow -->|Yes| Resolve[Resolve preferred platforms]
    Resolve --> Log[send_to_home_log]
    Log --> Enabled{enable_direct_notifications on?}
    Enabled -->|No| Stop
    Enabled -->|Yes| Send[Send to preferred platforms]
```

Quiet hours start at `input_datetime.childrens_bed_time` and end at 07:30. During quiet hours, any one of these conditions lets a text through. The direct notification switch still controls delivery.

| Condition | Details |
|-----------|---------|
| `suppress_if_quiet` is false | The caller explicitly allows overnight delivery. The default is true. |
| `priority` is `high` or `critical` | The default priority is `normal`. |
| Message contains a bypass keyword | Matching ignores case and checks the message body for `emergency`, `fire`, `gas`, `water`, `leak`, `intruder`, `alarm`, `breach`, `danger`, `alert`, `critical`, `urgent`, `smoke`, or `carbon monoxide`. |

URL-based direct notifications use their own quiet-time schedule and bypass rules.

### Attachments And URLs

| Script | Home Log | Direct Delivery | Notes |
|--------|----------|-----------------|-------|
| `script.send_home_log_with_local_attachments` | Discord when home log is not off | Discord, and Telegram when `people` is supplied and direct notifications are enabled | The script computes mobile and WhatsApp platform lists but does not send local attachments to them. |
| `script.send_home_log_with_url` | Discord when home log is not off | No direct delivery | Sends URL attachments to home-log channels only. |
| `script.send_direct_notification_with_url` | Always calls `send_to_home_log` first | Discord, Mobile, Telegram, and WhatsApp when quiet/direct gates pass | Discord, Telegram, and WhatsApp include the URL in or alongside the text rather than using every platform's attachment API. |

### Actionable Notifications

The actionable scripts in `notifications.yaml` use the preferred platforms and require `input_boolean.enable_direct_notifications` to be on.

The two-button script reads the person IDs from the target and looks up each recipient's selected platforms. On mobile it sends both actions through the Companion App. It looks up the registered device name using `notify.top_dog`, `notify.terina_pixel_11_pro`, `notify.iphone` or `notify.ashlee_s_ipad`. Telegram recipients get the message as text. Select Mobile to use the utility fridge and office fan buttons.

```mermaid
sequenceDiagram
    participant Caller as Automation
    participant Send as Actionable send script
    participant Mobile as Mobile app
    participant Router as Mobile Notification Action Router
    participant Target as Target script/entity

    Caller->>Send: message, people, action names
    Send->>Mobile: Notification with actions
    Mobile->>Router: mobile_app_notification_action event
    Router->>Target: Run matching action branch
```

The callback router only handles Home Assistant mobile app action events. Telegram callback events are logged in `telegram.yaml`; this folder does not route Telegram callbacks to the same action table.

### Delayed Notifications

`script.announce_delayed_notifications` reads `todo.danny_s_notifications` and `todo.shared_notifications` for items with `needs_action` status.

| Behavior | Details |
|----------|---------|
| Recipient branch | The YAML has a Danny branch that runs when `people.entity_id` includes `person.danny`, or when no people are given. |
| Message contents | Danny-specific items and shared items are combined into one direct notification titled `Delayed Announcements`. It is sent during quiet hours too, because the items are cleared afterwards. |
| Completion | When `test` is false, Danny's items and all shared items are marked complete by `uid` after they are sent. Shared items stay stored if nobody was sent them. |
| Test mode | When `test` is true, matching items are sent but not completed. |

## Technical Reference

### Automations

| ID | Alias | File |
|----|-------|------|
| `1653739708849` | Telegram: Event Received | `telegram.yaml` |
| `1653739708850` | Telegram: Message Received | `telegram.yaml` |
| `1653739708851` | Telegram: Callback Received | `telegram.yaml` |
| `1625924056779` | Mobile Notification Action Router | `message_callback.yaml` |
| `1798836300000` | Light Signals: Show Active Signals | `light_signals.yaml` |

### Scripts

| Script | File |
|--------|------|
| `script.send_to_home_log` | `notifications.yaml` |
| `script.send_direct_notification` | `notifications.yaml` |
| `script.send_direct_notification_with_url` | `notifications.yaml` |
| `script.send_home_log_with_local_attachments` | `notifications.yaml` |
| `script.send_home_log_with_url` | `notifications.yaml` |
| `script.send_actionable_notification_with_2_buttons` | `notifications.yaml` |
| `script.send_actionable_notification_with_3_buttons` | `notifications.yaml` |
| `script.post_to_hass_agent` | `notifications.yaml` |
| `script.announce_delayed_notifications` | `notifications.yaml` |
| `script.post_home_assistant_direct_notification` | `home_assistant_mobile.yaml` |
| `script.post_to_home_assistant_with_url_attachment` | `home_assistant_mobile.yaml` |
| `script.post_actionable_notification_to_home_assistant_with_2_buttons` | `home_assistant_mobile.yaml` |
| `script.post_actionable_notification_to_home_assistant_with_3_buttons` | `home_assistant_mobile.yaml` |
| `script.post_discord_notification` | `discord.yaml` |
| `script.post_to_discord_with_url_attachment` | `discord.yaml` |
| `script.post_to_discord_with_local_attachments` | `discord.yaml` |
| `script.post_telegram_direct_notification` | `telegram.yaml` |
| `script.post_to_telegram_home_log_with_local_attachments` | `telegram.yaml` |
| `script.post_whatsapp_direct_notification` | `callmebot.yaml` |

### Notify Services And Delivery Services

| Service Or Object | File | Used For |
|-------------------|------|----------|
| `notify.danny_s_whatsapp` | `callmebot.yaml` | Danny WhatsApp via CallMeBot REST notify. |
| `notify.terina_s_whatsapp` | `callmebot.yaml` | Terina WhatsApp via CallMeBot REST notify. |
| `notify.home_assistant` | `discord.yaml` | Discord text and local attachment messages. |
| `telegram_bot.send_message` | `telegram.yaml` | Telegram bot text replies and direct notifications. |
| `telegram_bot.send_photo` | `telegram.yaml` | Telegram local attachment/photo delivery. |
| `notify.mobile_app_top_dog` | `home_assistant_mobile.yaml`, `notifications.yaml` | Danny mobile app and default sends. |
| `notify.mobile_app_terina_pixel_11_pro` | `home_assistant_mobile.yaml`, `notifications.yaml` | Terina mobile app. |
| `notify.mobile_app_ipad_air_4th_generation_6730` | `home_assistant_mobile.yaml`, `notifications.yaml` | Leo mobile app. |
| `notify.ashlee_s_ipad` | `home_assistant_mobile.yaml` | Ashlee mobile app via `notify.send_message`. |
| `notify.mobile_app_ipad_2` | `notifications.yaml` | Ashlee actionable notifications in wrapper scripts. |

## Important Entities

| Type | Entities |
|------|----------|
| People | `person.danny`, `person.terina`, `person.leo`, `person.ashlee` |
| Master switches | `input_boolean.enable_direct_notifications` |
| Logging controls | `input_select.home_log_level`, `input_text.home_log_platforms` |
| Direct routing | `input_text.direct_message_list` |
| Quiet-time controls | `input_datetime.childrens_bed_time`, `schedule.notification_quiet_time` |
| Discord configuration | `input_text.discord_home_log_channel_id`, `input_text.discord_direct_notification_channel_id`, `input_text.dannys_discord_chat_id`, `input_text.terinas_discord_chat_id`, `input_text.leos_discord_chat_id`, `input_text.ashlees_discord_chat_id` |
| Telegram configuration | `input_text.telegram_config_id`, `input_text.dannys_telegram_chat_id` |
| Delayed notification todos | `todo.danny_s_notifications`, `todo.shared_notifications` |
| Callback targets | `cover.bedroom_blinds`, `switch.server_fan`, `fan.office_ceiling_fan`, `switch.utility_fridge`, `switch.ecoflow_kitchen_plug`, `switch.freezer`, `input_select.home_mode`, `light.attic`, `update.home_assistant_core_update`, `select.zappi_myenergi_zappi_charge_mode` |

## Configuration Inputs

| Entity | Used For |
|--------|----------|
| `input_select.home_log_level` | Turns home-log posts off or allows messages whose `log_level` equals the selected level. |
| `input_text.home_log_platforms` | Enables Discord home-log delivery by containing those platform names. |
| `input_boolean.enable_direct_notifications` | Master switch for direct, attachment-direct, and actionable sends. |
| `input_text.direct_message_list` | Default preferred-platform source used by `get_preferred_direct_message_platform.jinja` when no people list is supplied. |
| `input_datetime.childrens_bed_time` | Start of the bedtime window used by `send_direct_notification`. |
| `schedule.notification_quiet_time` | Quiet-time schedule used by URL direct notifications. |
| Platform channel and ID input texts | Route Discord, and Telegram messages to the right channels, users, and chat IDs. |

## Maintenance Notes

| Symptom | First Things To Check |
|---------|-----------------------|
| Home-log messages missing | `input_select.home_log_level`, requested `log_level`, and whether `input_text.home_log_platforms` contains `Discord`. |
| Direct messages missing | `input_boolean.enable_direct_notifications`, the selected people, and the preferred-platform output from `input_text.direct_message_list`. |
| Direct texts arrive at unexpected times | Check the bedtime helper and the script trace for a priority override, a bypass keyword, or `suppress_if_quiet: false`. |
| URL direct messages missing | Check `schedule.notification_quiet_time`, `priority`, bypass keywords, and `input_boolean.enable_direct_notifications`. |
| Telegram replies missing | Check Telegram bot integration, `input_text.telegram_config_id`, `input_text.dannys_telegram_chat_id`, and conversation agent availability. |
| Mobile action button does nothing | Check the action string exactly matches one of the callback-router action names. |
| WhatsApp missing | Confirm the CallMeBot phone and API-key secrets and whether `people` contains `person.danny` or `person.terina`. |
| Delayed notifications do not clear | Run `script.announce_delayed_notifications` with `test: false` and check the two todo lists for `needs_action` items. |

## Related Documentation

| Document | Purpose |
|----------|---------|
| [Integrations Overview](../README.md) | Other integration packages. |
| [Energy](../energy/README.md) | Energy automations that commonly send notifications. |
| [Transport](../transport/README.md) | Zappi and transport notifications, including the `zappi_stop` callback target. |
| [Office](../../rooms/office/README.md) | Example room package using notification scripts for fan and status alerts. |

*Last updated: 2026-06-27*
