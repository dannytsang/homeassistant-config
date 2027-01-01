[<- Back to Integrations README](README.md) · [Packages README](../README.md) · [Main README](../../README.md)

# Dawarich Location Publishing

This package sends Home Assistant Companion app device tracker updates directly
to the native Dawarich points API. Terina and Leo continue to use the separate
[OwnTracks package](owntracks_README.md) until their individual Dawarich
accounts are ready.

## Automations

| Automation | ID | Source tracker | Destination | Mode |
|------------|----|----------------|-------------|------|
| `People: Update Danny's Dawarich` | `1744064001680` | `device_tracker.top_dog` | `rest_command.dawarich_location_danny` | `single` |

The automation runs on changes to its source device tracker.

## Dawarich setup

Before deploying, configure the following secrets in the live Home Assistant
`secrets.yaml`; never commit real values.

```yaml
dawarich_api_url: "https://your-dawarich-host/api/v1/points"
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

The automation builds a GeoJSON-style Point feature from the triggering device
tracker state (manual runs use the current tracker state). The REST command
wraps it in a `locations` array and serializes it as JSON using `to_json`.

- Required: feature and geometry types, coordinates in longitude/latitude order,
  and the tracker state's last-updated Unix timestamp. `device_id` remains `ha`
  for continuity with imported records.
- Optional properties: altitude, vertical accuracy, horizontal accuracy, speed,
  and course.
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
