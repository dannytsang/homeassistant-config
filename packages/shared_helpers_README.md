[<- Back to Packages README](README.md) · [Main README](../README.md)

# Shared Helpers

*Last updated: 2026-12-28*

A utility script for other packages to call. It does not control hardware directly. The stairs package is currently its only caller.

---

## Contents

- [Scripts](#scripts)
- [Dependencies](#dependencies)

---

## Scripts

### `script.log_with_clock`

**Alias:** Send Log Message with Clock Emoji

Wraps `script.send_to_home_log` with an automatic clock emoji that reflects the current hour and minute. Callers pass a title, message body, and optional log level; the script calls `script.get_clock_emoji` to resolve the correct emoji and prepends it to the message before forwarding to the home log.

| Field | Required | Default | Description |
|---|---|---|---|
| `title` | Yes | — | Log message title (e.g. `🧑‍🍳 Kitchen`) |
| `message` | Yes | — | Log message body (multi-line supported) |
| `log_level` | No | `Debug` | Filter level: `Debug`, `Normal`, or `Important` |

**Mode:** `single`

---

## Dependencies

| Entity | Purpose |
|---|---|
| `script.get_clock_emoji` | Resolves a Unicode clock emoji for the current hour/minute |
| `script.send_to_home_log` | Writes log entries to the home log notification channel |
