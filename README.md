# Fingerprinted

Home Assistant integration that turns an ESPHome-connected fingerprint reader
(R307, R503, R503-RGB, ZFM-20, …, via the
[`fingerprint_grow`](https://esphome.io/components/fingerprint_grow/) component)
into a device with enriched events, per-user finger management and clean actions.

## How it works

```
ESP homeassistant.event ─► ESPHome integration ─► bus: esphome.<node>_finger_scan_matched {finger_id: "3"}
                                                     │
                           Fingerprinted listener ◄──┘  slot 3 → Alice / right_index
                                                     │
            event.<reader>_scan (matched, user_name=Alice, finger=right_index, …)
            bus: fingerprinted_event {type: matched, user_name: Alice, …}
```

The raw `esphome.*` events still fire, so existing automations keep working.

## Requirements

- Home Assistant 2026.10 or later.
- The ESP added to the ESPHome integration.
- ESP YAML that fires `homeassistant.event`s and exposes API actions for the reader.
  Use [`esphome/fingerprinted.yaml`](esphome/fingerprinted.yaml) as a package to
  get the default names, or keep your own names and map them during setup.

## Install

- **HACS:** add this repo as a custom repository (type: Integration), install, restart HA.
- **Manual:** copy `custom_components/fingerprinted` into `config/custom_components/`, restart HA.

## Setup

**Settings → Devices & services → Add integration → Fingerprinted**

1. **Pick the ESP.** ESPHome devices are listed, best match first.
2. **Map actions.** Each reader action (enroll, cancel enroll, delete, delete all,
   LED control) is matched to one of the ESP's API actions. Guesses are prefilled,
   for example `rgb` → LED control. Set the reader capacity (R503: 200, R307: 1000).
3. **Map events.** Names are prefilled as `esphome.<node>_finger_scan_matched` and
   so on, and you can edit them freely. Tick **Capture events** and touch the
   sensor to pick from the events the ESP actually sent.

To change the mapping later, open the integration's **Configure** menu.

## Users and fingers

On the integration page, use **Add user** to add a person (`person.*`) or a
plain name. Then open the user and choose **Manage fingers** to:

- **Enroll a finger:** the dialog waits while you scan the finger on the reader.
- **Assign an existing slot:** link a fingerprint enrolled outside HA.
- **Remove a finger:** also deletes the fingerprint from the reader.
- **Rename** the user.

Deleting a user deletes all their fingerprints from the reader.

If an unknown slot matches, a repair issue tells you to assign it.

## Entities

| Entity | Description |
|---|---|
| `event.<reader>_scan` | `matched` / `unmatched`. Attributes: `user_name`, `person_entity_id`, `user_id`, `finger`, `finger_id`, `confidence` |
| `event.<reader>_enrollment` | `scan` / `done` / `failed`, with the same attributes plus `scan_num` |
| `sensor.<reader>_last_user` | Last matched user |
| `sensor.<reader>_last_finger` | Last matched finger |
| `sensor.<reader>_enrolled_fingers` | Number of mapped fingerprints |

## Actions

`reader` is the reader device. You can leave it out when only one reader is set up.

| Action | Fields |
|---|---|
| `fingerprinted.enroll` | `user` (name, `person.*` or user id), `finger`, `num_scans`, `timeout`. Returns `{finger_id}` |
| `fingerprinted.cancel_enroll` | — |
| `fingerprinted.delete` | `user` + `finger`, or `finger_id` |
| `fingerprinted.delete_all` | `confirm: true` |
| `fingerprinted.led_control` | `state`, `color`, `speed`, `count` (aura LED readers only) |

## Example automation

Unlock the door when Alice's finger matches (event entities, HA 2026.12+ `event.received`):

```yaml
triggers:
  - trigger: event.received
    target:
      entity_id: event.d1_mini_finger_fingerprint_reader_scan
    options:
      event_type:
        - matched
conditions:
  - condition: state
    entity_id: event.d1_mini_finger_fingerprint_reader_scan
    attribute: person_entity_id
    state: person.alice
actions:
  - action: lock.unlock
    target:
      entity_id: lock.front_door
mode: single
```

On older releases use a `state` trigger on the event entity and check the
`event_type` attribute, or an `event` trigger on `fingerprinted_event`.

## Development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements_test.txt
pytest
ruff check . && ruff format --check .
```
