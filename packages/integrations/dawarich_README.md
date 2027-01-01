[<- Back to Integrations README](README.md) · [Packages README](../README.md) · [Main README](../../README.md)

# Dawarich Location Publishing

This package sends Home Assistant Companion app device tracker updates directly
to the native Dawarich points API. Each person uses a separate API key so their
location history stays in their own account.

## Automations

| Automation | ID | Source tracker | Destination | Mode |
|------------|----|----------------|-------------|------|
| `People: Update Danny's Dawarich` | `1744064001680` | `device_tracker.top_dog` | `rest_command.dawarich_location_danny` | `single` |
| `People: Update Terina's Dawarich` | `1744064001681` | `device_tracker.terina_pixel_11_pro` | `rest_command.dawarich_location_terina` | `single` |
| `People: Update Leo's Dawarich` | `1744064001682` | `device_tracker.iphone` | `rest_command.dawarich_location_leo` | `single` |

Each automation runs on changes to its source device tracker and shares the
same payload template. The REST commands use separate, static authorization
headers.

## Dawarich setup

Before deploying, configure the following secrets in the live Home Assistant
`secrets.yaml`; never commit real values.

```yaml
dawarich_api_url: "https://your-dawarich-host/api/v1/points"
dawarich_authorization_danny: "Bearer DANNY_API_KEY"
dawarich_authorization_terina: "Bearer TERINA_API_KEY"
dawarich_authorization_leo: "Bearer LEO_API_KEY"
```

Obtain each key from its corresponding user's Dawarich Account API access
settings. Do not reuse one person's key for another. Authorization is set in
the REST command rather than passed through automation action data.

After deploying, reload RESTful commands (`rest_command.reload`) and check
that all three actions are registered. Reload automations if needed. Verify a
fresh Companion app location update appears in each correct Dawarich account.
Migrate outstanding historical data and retain the original archived recordings
before retiring the legacy recorder and frontend.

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
