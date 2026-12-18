# <img src="assets/title.png" alt="Fingerprinted">

[![Validate](https://github.com/the8tre/fingerprinted/actions/workflows/validate.yml/badge.svg)](https://github.com/the8tre/fingerprinted/actions/workflows/validate.yml)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories)
[![License](https://img.shields.io/github/license/the8tre/fingerprinted.svg)](LICENSE)
[![GitHub Release](https://img.shields.io/github/release/the8tre/fingerprinted.svg)](https://github.com/the8tre/fingerprinted/releases)

**Fingerprint access control for Home Assistant.** Connect an ESPHome fingerprint reader, enroll your household members, and build automations that know *who* scanned — not just *that* someone did.

---

## What you can do

- **Link to HA [persons](https://www.home-assistant.io/integrations/person/)** — no more struggling to remember which slot is which finger for which person. Users are named, linked to your existing persons, and follow renames automatically across all automations, entities and notifications.
- **Know who opened the garage door** — every scan carries the user name, so your automation log and notifications are human-readable.
- **Per-user scenarios** — unlock the front door for Alice, turn on her welcome scene, and log the entry, all from a single trigger.
- **Panic finger** — assign one finger per user to a silent alert: unlock as usual but send a notification at the same time.
- **Schedule-limited access** — give the cleaner access only on Tuesday mornings; the trigger fires but a time condition gates the unlock.
- **Temporary rental access** — enroll a guest, set an automation that only unlocks between their check-in and check-out dates, remove their fingerprint on departure.

---

## Requirements

- Home Assistant 2026.10 or later
- An ESPHome fingerprint reader added to the **ESPHome integration** (see supported readers below)
- ESP YAML that fires `homeassistant.event`s and exposes API actions. Use [`esphome/fingerprinted.yaml`](esphome/fingerprinted.yaml) as a package to get the default names, or map your own names during setup.

---

## Supported readers

| Reader | ESPHome component | Capacity |
| --- | --- | --- |
| R503 / R503-RGB | [`fingerprint_grow`](https://esphome.io/components/fingerprint_grow/) | 200 |
| R503S | [`fingerprint_grow`](https://esphome.io/components/fingerprint_grow/) | 150 |
| R307 | [`fingerprint_grow`](https://esphome.io/components/fingerprint_grow/) | 1000 |
| ZFM-20 | [`fingerprint_grow`](https://esphome.io/components/fingerprint_grow/) | 162 |
| FPC2532 | [`fingerprint_FPC2532`](https://github.com/luigi-pi/fingerprint_fpc2532) | 30 |

Any reader that exposes the same ESPHome API actions and events will also work — the integration lets you map custom service and event names during setup.

---

## Install

### HACS (recommended)

1. Add this repository to HACS:

   [![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=the8tre&repository=fingerprinted&category=integration)

   or manually: **HACS → ⋮ → Custom repositories** → URL `https://github.com/the8tre/fingerprinted`, category **Integration**.

2. Install **Fingerprinted** and restart Home Assistant.

### Manual

Copy `custom_components/fingerprinted` into your `config/custom_components/` directory and restart Home Assistant.

---

## Setup

[![Add integration](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=fingerprinted)

or **Settings → Devices & services → Add integration → Fingerprinted**.

| | |
|---|---|
| **1. Pick the ESPHome device and name the reader.** ESPHome devices are listed, best match first. | <img src="assets/setup_1.png" width="800"> |
| **2. Map actions.** Each reader action (enroll, delete, LED control, …) is matched to one of the ESPHome device's API actions. Names are prefilled from common conventions. | <img src="assets/setup_2.png" width="800"> |
| **3. Map events.** Tick **Capture events** and touch the sensor to pick the events the ESPHome device actually sends. | <img src="assets/setup_3.png" width="800"> |
| **4. Name and assign** the reader device to an area (optional). | <img src="assets/setup_4.png" width="800"> |

To change the mapping later: open the integration and choose **Configure**.

---

## Users and fingerprints

On the integration page, use **Add user** to add a person (`person.*`) or a plain name. Then open the user and choose **Manage fingerprints** to:

- **Enroll a fingerprint** — the dialog waits while you place the finger on the reader.
- **Assign an existing slot** — link a fingerprint enrolled outside HA.
- **Remove a fingerprint** — also deletes it from the reader.
- **Rename** the user (plain names only; person-linked users follow the person).

Deleting a user removes all their fingerprints from the reader. If an unknown slot matches, a repair issue prompts you to assign it.

![Integration page](assets/configuration.png)

---

## Lovelace card

Fingerprinted ships a built-in dashboard card for managing users and fingerprints directly from your dashboard — no need to open the integration settings.

![Lovelace card](assets/card.png)

From the card you can add users, enroll or delete fingerprints, and see each user's enrolled fingerprints at a glance.

Add it to your dashboard in YAML:

```yaml
type: custom:fingerprinted-card
```

> The card is registered automatically when the integration loads — no manual resource configuration needed.

---

## Entities

### Reader device

| Entity | Description |
| --- | --- |
| `event.<reader>_scan` | `matched` / `unmatched`. Attributes: `user_name`, `person_entity_id`, `user_id`, `finger`, `finger_id`, `confidence` |
| `event.<reader>_enrollment` | `scan` / `done` / `failed`, same attributes plus `scan_num` |
| `sensor.<reader>_last_user` | Last matched user |
| `sensor.<reader>_last_finger` | Last matched finger |
| `sensor.<reader>_enrolled_fingerprints` | Number of mapped fingerprints |

### User devices

Each user is a device linked to the reader. Adding, renaming or removing a user updates its device immediately.

| Entity | Description |
| --- | --- |
| `event.<user>_fingerprint` | This user's events only: `matched`, `enrolled`, `enrollment_failed`. Attributes: `finger`, `finger_id`, `confidence` |
| `sensor.<user>_enrolled_fingerprints` | Number of enrolled fingerprints. Attributes: finger → slot (e.g. `right_index: 3`) |
| `sensor.<user>_fingerprints` | Readable list, e.g. `Left thumb, Right index` |
| `sensor.<user>_last_scan` | When the user's finger last matched (kept across restarts) |

Each enrolled fingerprint is a child device of its user ("Right index", …), added on enroll and removed with the fingerprint:

| Entity | Description |
| --- | --- |
| Slot (diagnostic) | Slot number (`finger_id`) on the reader |
| Last match | When this fingerprint last matched, with its `confidence` |

---

## Actions

`reader` is the reader device. It can be omitted when only one reader is configured.

| Action | Fields |
| --- | --- |
| `fingerprinted.enroll` | `user` (name, `person.*` or user id), `finger`, `num_scans`, `timeout`, `replace`. Returns `{finger_id}`. An already-enrolled fingerprint is refused unless `replace: true`. |
| `fingerprinted.cancel_enroll` | — |
| `fingerprinted.delete` | `user` + `finger`, or `finger_id` |
| `fingerprinted.delete_all` | `confirm: true` |
| `fingerprinted.led_control` | `state`, `color`, `speed`, `count` — R503-RGB and similar only (see below) |

### LED control parameters

Only readers with an aura LED (R503-RGB, and other `fingerprint_grow` readers with RGB support) expose the `led_control` action. Map it to the `rgb` or `aura_led_control` service during setup; leave it unmapped for readers without an LED (R307, FPC2532, …).

| Parameter | Values | Default | Description |
| --- | --- | --- | --- |
| `state` | `breathing`, `flashing`, `always_on`, `always_off`, `gradual_on`, `gradual_off` | `flashing` | LED effect |
| `color` | `red`, `blue`, `purple`, `green`, `yellow`, `cyan`, `white` | `blue` | LED color |
| `speed` | 0–255 | 100 | Effect speed |
| `count` | 0–255 | 0 | Repetitions; `0` = infinite |

---

## Automation triggers

Use the Fingerprinted triggers (**automation editor → Add trigger → Fingerprinted**) instead of raw ESPHome events — they filter by user, finger and reader, and carry enriched data directly on `trigger.*`.

| Trigger | Fires when | Options (all optional) |
| --- | --- | --- |
| `fingerprinted.matched` | An enrolled user's fingerprint is recognized | `users`, `fingerprints`, `readers` |
| `fingerprinted.unknown_finger` | A fingerprint isn't recognized, or matches an unassigned slot | `readers` |
| `fingerprinted.enrolled` | A fingerprint has been enrolled | `users`, `fingerprints`, `readers` |
| `fingerprinted.enrollment_failed` | Enrolling a fingerprint fails | `users`, `readers` |

`users` accepts user devices in the editor, or `person.alice` / a user name in YAML. The trigger data exposes `trigger.user_name`, `trigger.person_entity_id`, `trigger.user_id`, `trigger.finger`, `trigger.finger_id`, `trigger.confidence` and `trigger.reader_device_id`.

```yaml
# Unlock when Alice's fingerprint matches, on any reader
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

### Blueprint

A ready-made blueprint for the most common case — **run an action when a fingerprint is scanned** — is included in the repository and can be imported directly:

[![Import blueprint](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fthe8tre%2Ffingerprinted%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffingerprinted%2Ffingerprint_action.yaml)

## Automation condition

`fingerprinted.scanned_by` (**automation editor → Add condition → Fingerprinted**) checks the scan that triggered the automation against `users` and/or `fingerprints`. Both are optional; when both are set the scan must match both. Use it to branch per user inside a single automation:

![Condition editor](assets/automation.png)

```yaml
# Bob's left little finger: silent panic (unlock + alert)
# Bob normally: unlock
# Alice on Tuesday mornings: unlock
# Anyone else: red LED
triggers:
  - trigger: fingerprinted.matched
actions:
  - choose:
      - conditions:
          - condition: fingerprinted.scanned_by
            options:
              users: [person.bob]
              fingerprints: [left_little]
        sequence:
          - action: notify.notify
            data:
              message: "Bob used the panic finger"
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

---

## License

[MIT](LICENSE)
