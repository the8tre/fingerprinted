# <img src="title.png"> 

[![Validate](https://github.com/the8tre/fingerprinted/actions/workflows/validate.yml/badge.svg)](https://github.com/the8tre/fingerprinted/actions/workflows/validate.yml)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories)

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

- **HACS:** HACS → ⋮ → Custom repositories → add `https://github.com/the8tre/fingerprinted`
  (type: Integration), install **Fingerprinted**, restart HA.

  [![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=the8tre&repository=fingerprinted&category=integration)
- **Manual:** copy `custom_components/fingerprinted` into `config/custom_components/`, restart HA.

## Setup

**Settings → Devices & services → Add integration → Fingerprinted**

1. **Pick the ESP and name the reader.** ESPHome devices are listed, best match
   first. The reader name (default "Fingerprint reader") is used for its device
   and entities, e.g. `event.fingerprint_reader_scan`.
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

### Reader device

| Entity                             | Description                                                                                                          |
| ---------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| `event.<reader>_scan`              | `matched` / `unmatched`. Attributes: `user_name`, `person_entity_id`, `user_id`, `finger`, `finger_id`, `confidence` |
| `event.<reader>_enrollment`        | `scan` / `done` / `failed`, with the same attributes plus `scan_num`                                                 |
| `sensor.<reader>_last_user`        | Last matched user                                                                                                    |
| `sensor.<reader>_last_finger`      | Last matched finger                                                                                                  |
| `sensor.<reader>_enrolled_fingers` | Number of mapped fingerprints                                                                                        |

### User devices

Each user is a device, connected via the reader. Adding, renaming or removing
a user updates its device right away.

| Entity                           | Description                                                                                                          |
| -------------------------------- | -------------------------------------------------------------------------------------------------------------------- |
| `event.<user>_fingerprint`       | This user's events only: `matched`, `enrolled`, `enrollment_failed`. Attributes: `finger`, `finger_id`, `confidence` |
| `sensor.<user>_enrolled_fingers` | Number of enrolled fingers. Attributes: finger → slot (e.g. `right_index: 3`)                                        |
| `sensor.<user>_fingers`          | Readable list, e.g. `Left thumb, Right index`                                                                        |
| `sensor.<user>_last_scan`        | When the user's finger last matched (kept across restarts)                                                           |

Each enrolled finger is a child device of its user ("Right index", …), added on
enroll and removed with the finger:

| Entity            | Description                                          |
| ----------------- | ---------------------------------------------------- |
| Slot (diagnostic) | Slot (`finger_id`) of the finger on the reader       |
| Last match        | When this finger last matched, with its `confidence` |

## Actions

`reader` is the reader device. You can leave it out when only one reader is set up.

| Action                        | Fields                                                                                                                                                                                                 |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `fingerprinted.enroll`        | `user` (name, `person.*` or user id), `finger`, `num_scans`, `timeout`, `replace`. Returns `{finger_id}`. An enrolled finger is refused unless `replace: true`, which enrolls it again in its own slot |
| `fingerprinted.cancel_enroll` | —                                                                                                                                                                                                      |
| `fingerprinted.delete`        | `user` + `finger`, or `finger_id`                                                                                                                                                                      |
| `fingerprinted.delete_all`    | `confirm: true`                                                                                                                                                                                        |
| `fingerprinted.led_control`   | `state` (default `flashing`), `color`, `speed`, `count` (aura LED readers only)                                                                                                                        |

## Automation triggers

Automations don't need to know about the reader or its entities. Use the
Fingerprinted triggers (automation editor → Add trigger → Fingerprinted):

| Trigger                           | Fires when                                                           | Options (all optional)        |
| --------------------------------- | -------------------------------------------------------------------- | ----------------------------- |
| `fingerprinted.matched`           | An enrolled user's finger is recognized                              | `users`, `fingers`, `readers` |
| `fingerprinted.unknown_finger`    | A finger isn't recognized, or matches a print not assigned to a user | `readers`                     |
| `fingerprinted.enrolled`          | A finger has been enrolled                                           | `users`, `fingers`, `readers` |
| `fingerprinted.enrollment_failed` | Enrolling a finger fails                                             | `users`, `readers`            |

`users` takes user devices in the editor. In YAML it also accepts a person
(`person.alice`) or a user name. `readers` takes reader devices.

The trigger data has `trigger.user_name`, `trigger.person_entity_id`,
`trigger.user_id`, `trigger.finger`, `trigger.finger_id`, `trigger.confidence`
and `trigger.reader_device_id`, so actions don't have to read entity attributes.

```yaml
# Unlock when Alice's finger matches, on any reader
triggers:
  - trigger: fingerprinted.matched
    options:
      users:
        - person.alice
actions:
  - action: lock.unlock
    target:
      entity_id: lock.front_door
mode: single
```

```yaml
# Notify on unknown fingers
triggers:
  - trigger: fingerprinted.unknown_finger
actions:
  - action: notify.notify
    data:
      message: >
        Unknown finger on the reader
        {{ '(slot ' ~ trigger.finger_id ~ ')' if trigger.finger_id is not none }}
mode: queued
```

## Automation condition

`fingerprinted.scanned_by` (automation editor → Add condition → Fingerprinted)
checks the scan that started the automation against `users` and/or
`fingers`, both optional and taking the same values as the triggers. With
both set, the scan must match both. It's false for scans without a user, and
when the automation wasn't started by a Fingerprinted trigger (or an event
trigger on `fingerprinted_event`).

It lets one trigger branch per user or finger, without templates:

```yaml
# Bob any time (left little finger also raises an alert),
# Alice on Tuesday mornings only, everyone else gets a red LED
triggers:
  - trigger: fingerprinted.matched
actions:
  - choose:
      - conditions:
          - condition: fingerprinted.scanned_by
            options:
              users: [person.bob]
              fingers: [left_little]
        sequence:
          - action: notify.notify
            data:
              message: Bob used the panic finger
          - action: lock.unlock
            target:
              entity_id: lock.front_door
      - conditions:
          - condition: fingerprinted.scanned_by
            options:
              users: [person.bob]
        sequence:
          - action: lock.unlock
            target:
              entity_id: lock.front_door
      - conditions:
          - condition: fingerprinted.scanned_by
            options:
              users: [person.alice]
          - condition: time
            weekday: tue
            after: "06:00:00"
            before: "12:00:00"
        sequence:
          - action: lock.unlock
            target:
              entity_id: lock.front_door
    default:
      - action: fingerprinted.led_control
        data:
          state: flashing
          color: red
          count: 3
mode: queued
```

## Development

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements_test.txt
pytest
ruff check . && ruff format --check .
```

## License

[MIT](LICENSE)
