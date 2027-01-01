[<- Back to Integrations README](README.md) · [Packages README](../README.md) · [Main README](../../README.md)

# OwnTracks Location Publishing

This package republishes selected Home Assistant device tracker updates to MQTT
using the OwnTracks location payload format. Danny's location now uses the
separate [Dawarich package](dawarich_README.md).

Background reference: <https://devblog.yvn.no/posts/replacing-maps-timeline-with-owntracks/>

## Automations

| Automation | ID | Source tracker | MQTT topic | Mode |
|------------|----|----------------|------------|------|
| `People: Update Terina's Owntracks` | `1744064001681` | `device_tracker.terina_pixel_11_pro` | `owntracks/terina/oneplus` | `single` |
| `People: Update Leo's Owntracks` | `1744064001682` | `device_tracker.iphone` | `owntracks/leo/iphone` | `single` |

Each automation runs on source device tracker changes and publishes a retained
OwnTracks-style location message. Existing payload and MQTT behaviour are
unchanged until the remaining users have individual Dawarich accounts.

Do not retire the recorder until these users have migrated and historical
recordings are archived.
