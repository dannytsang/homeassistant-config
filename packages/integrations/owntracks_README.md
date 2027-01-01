[<- Back to Integrations README](README.md) · [Packages README](../README.md) · [Main README](../../README.md)

# Passive Location Publishing

This package uses Home Assistant Companion app device tracker updates to
record location history. Danny's location is sent directly to Dawarich's
OwnTracks-compatible API; Terina and Leo continue to use their existing
OwnTracks MQTT topics until their individual Dawarich accounts are ready.

Background reference: <https://devblog.yvn.no/posts/replacing-maps-timeline-with-owntracks/>

## Automations

| Automation | ID | Source tracker | Destination | Mode |
|------------|----|----------------|-------------|------|
| `People: Update Danny's Owntracks` | `1744064001680` | `device_tracker.top_dog` | `rest_command.dawarich_location_danny` | `single` |
| `People: Update Terina's Owntracks` | `1744064001681` | `device_tracker.terina_pixel_11_pro` | `owntracks/terina/oneplus` (MQTT) | `single` |
| `People: Update Leo's Owntracks` | `1744064001682` | `device_tracker.iphone` | `owntracks/leo/iphone` (MQTT) | `single` |

Each automation runs on changes to its source device tracker. The legacy MQTT
automations retain their existing payload and retain behaviour.

## Dawarich setup

Before deploying, configure the following secrets in the live Home Assistant
`secrets.yaml`; never commit real values.

```yaml
dawarich_owntracks_url: "https://your-dawarich-host/api/v1/owntracks/points"
dawarich_authorization_danny: "Bearer YOUR_PERSONAL_API_KEY"
```

Obtain the key from the user's Dawarich Account API access settings. Each
future user must use their own account and key. Authorization is set in the
REST command rather than passed through automation action data.

After deploying, reload RESTful commands (`rest_command.reload`) and check
that the new action is registered. Reload automations if needed. Verify a
fresh Companion app location update appears in the correct Dawarich account
before retiring the legacy recorder. Archive outstanding historical records.

## Dawarich payload

The automation builds a dictionary from the triggering device tracker state
(manual runs use the current tracker state). The REST command serializes it
as JSON using `to_json`.

- Required: `_type`, `t`, `tid`, latitude, longitude, and the tracker state's
  last-updated Unix timestamp.
- Optional: altitude, vertical accuracy, GPS accuracy, speed, and course.
  Missing or non-numeric values are omitted rather than replaced with zero.
- Unknown/unavailable states, invalid coordinates and the (0, 0) coordinate
  pair are not sent. Requests use HTTPS with certificate verification.

## Troubleshooting

| Symptom | Check |
|---------|-------|
| REST action missing | Reload RESTful commands after deploying the YAML. |
| HTTP 401 | Confirm the account API key and `Bearer ` prefix. |
| Location is stale | Check tracker attributes, automation trace and Dawarich's recent points. |
| No location sent | Check the tracker has valid GPS coordinates. |
| MQTT location missing for an unmigrated user | Check the source tracker and MQTT connection. |
