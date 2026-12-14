# Test fixtures

Real captures from the reference device: a D1 mini (ESP8266) with an R503
reader, running ESPHome `fingerprint_grow`, node name `esphome-web-a20d7c`.
`tests/fake_esp.py` builds the fake reader from them.

| File | Captured from | Used for |
|---|---|---|
| `d1_mini_esphome_diagnostics.json` | Settings → Devices & services → ESPHome → ⋮ → Download diagnostics | Fake config entry (node name, title, options) and device info (model, firmware) |
| `d1_mini_api_actions.json` | `GET /api/services`, `esphome` block | API action names and parameter schemas |
| `d1_mini_bus_events.yml` | Tools → Events, listening to `esphome.esphome_web_a20d7c_*` | Payload shape of each event (string values, `device_id`) |
| `d1_mini_device_logs.txt` | ESP logs at DEBUG level during scans and enrollments | Behaviour the fake reproduces: timing, failures, cancel |

When adding captures, remove personal data first: MAC, IP, encryption keys,
names and person IDs.
