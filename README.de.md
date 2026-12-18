# <img src="assets/title.png" alt="Fingerprinted">

[![Validate](https://github.com/the8tre/fingerprinted/actions/workflows/validate.yml/badge.svg)](https://github.com/the8tre/fingerprinted/actions/workflows/validate.yml)
[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories)
[![License](https://img.shields.io/github/license/the8tre/fingerprinted.svg)](LICENSE)
[![GitHub Release](https://img.shields.io/github/release/the8tre/fingerprinted.svg)](https://github.com/the8tre/fingerprinted/releases)

**Fingerabdruck-Zugangskontrolle für Home Assistant.** Verbinde einen ESPHome-Fingerabdruckleser, registriere die Mitglieder deines Haushalts und erstelle Automatisierungen, die wissen *wer* gescannt hat — nicht nur *dass jemand* es getan hat.

---

## Was du damit machen kannst

- **Verknüpfe mit HA-[Personen](https://www.home-assistant.io/integrations/person/)** — kein lästiges Merken mehr, welcher Slot welchem Finger welcher Person entspricht. Benutzer sind benannt, mit deinen bestehenden Personen verknüpft und folgen Umbenennungen automatisch in allen Automatisierungen, Entitäten und Benachrichtigungen.
- **Wissen, wer das Garagentor geöffnet hat** — jeder Scan enthält den Benutzernamen, damit deine Automatisierungsprotokolle und Benachrichtigungen menschenlesbar sind.
- **Benutzerspezifische Szenarien** — Öffne die Haustür für Alice, aktiviere ihre Willkommensszene und protokolliere den Eintritt — alles aus einem einzigen Auslöser.
- **Panikfinger** — Weise jedem Benutzer einen Finger für eine stille Warnung zu: normal entsperren, aber gleichzeitig eine Benachrichtigung senden.
- **Zeitlich begrenzter Zugang** — Gib dem Reinigungsdienst nur dienstags morgens Zugang; der Auslöser feuert, aber eine Zeitbedingung blockiert das Entsperren.
- **Temporärer Mieterzugang** — Registriere einen Gast, erstelle eine Automatisierung, die nur zwischen Ein- und Auschecken entsperrt, entferne den Fingerabdruck bei der Abreise.

---

## Voraussetzungen

- Home Assistant 2026.10 oder neuer
- Ein ESPHome-Fingerabdruckleser in der **ESPHome-Integration** (siehe unterstützte Leser unten)
- ESP-YAML, das `homeassistant.event`s sendet und API-Aktionen bereitstellt. Verwende [`esphome/fingerprinted.yaml`](esphome/fingerprinted.yaml) als Paket für die Standardnamen oder mappe deine eigenen Namen während der Einrichtung.

---

## Unterstützte Leser

| Leser | ESPHome-Komponente | Kapazität |
| --- | --- | --- |
| R503 / R503-RGB | [`fingerprint_grow`](https://esphome.io/components/fingerprint_grow/) | 200 |
| R503S | [`fingerprint_grow`](https://esphome.io/components/fingerprint_grow/) | 150 |
| R307 | [`fingerprint_grow`](https://esphome.io/components/fingerprint_grow/) | 1000 |
| ZFM-20 | [`fingerprint_grow`](https://esphome.io/components/fingerprint_grow/) | 162 |
| FPC2532 | [`fingerprint_FPC2532`](https://github.com/luigi-pi/fingerprint_fpc2532) | 30 |

Jeder Leser, der dieselben ESPHome-API-Aktionen und -Ereignisse bereitstellt, funktioniert ebenfalls — die Integration erlaubt das Zuordnen benutzerdefinierter Namen bei der Einrichtung.

---

## Installation

### HACS (empfohlen)

1. Füge dieses Repository zu HACS hinzu:

   [![In HACS öffnen](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=the8tre&repository=fingerprinted&category=integration)

   oder manuell: **HACS → ⋮ → Benutzerdefinierte Repositories** → URL `https://github.com/the8tre/fingerprinted`, Kategorie **Integration**.

2. Installiere **Fingerprinted** und starte Home Assistant neu.

### Manuell

Kopiere `custom_components/fingerprinted` in dein `config/custom_components/`-Verzeichnis und starte Home Assistant neu.

---

## Einrichtung

[![Integration hinzufügen](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=fingerprinted)

oder **Einstellungen → Geräte & Dienste → Integration hinzufügen → Fingerprinted**.

| | |
|---|---|
| **1. Wähle das ESPHome-Gerät und benenne den Leser.** ESPHome-Geräte werden aufgelistet, beste Übereinstimmung zuerst. | <img src="assets/setup_1.png" width="800"> |
| **2. Aktionen zuordnen.** Jede Lesegeräte-Aktion (Registrierung, Löschen, LED-Steuerung, …) wird einer der API-Aktionen des ESPHome-Geräts zugeordnet. Namen werden aus gebräuchlichen Konventionen vorausgefüllt. | <img src="assets/setup_2.png" width="800"> |
| **3. Ereignisse zuordnen.** Aktiviere **Ereignisse erfassen** und berühre den Sensor, um die Ereignisse auszuwählen, die das ESPHome-Gerät tatsächlich sendet. | <img src="assets/setup_3.png" width="800"> |
| **4. Benenne und weise** das Lesegerät einem Bereich zu (optional). | <img src="assets/setup_4.png" width="800"> |

Zum späteren Ändern der Zuordnung: Integration öffnen und **Konfigurieren** wählen.

---

## Benutzer und Fingerabdrücke

Auf der Integrationsseite verwende **Benutzer hinzufügen**, um eine Person (`person.*`) oder einen einfachen Namen hinzuzufügen. Öffne dann den Benutzer und wähle **Fingerabdrücke verwalten**, um:

- **Einen Fingerabdruck zu registrieren** — der Dialog wartet, während du den Finger auf den Leser legst.
- **Einen vorhandenen Slot zuzuweisen** — verknüpfe einen außerhalb von HA registrierten Fingerabdruck.
- **Einen Fingerabdruck zu löschen** — löscht ihn auch vom Leser.
- **Den Benutzer umzubenennen** (nur einfache Namen; personenverknüpfte Benutzer folgen der Person).

Das Löschen eines Benutzers entfernt alle seine Fingerabdrücke vom Leser. Wenn ein unbekannter Slot übereinstimmt, fordert ein Reparaturproblem dich auf, ihn zuzuweisen.

![Integrationsseite](assets/configuration.png)

---

## Lovelace-Karte

Fingerprinted enthält eine integrierte Dashboard-Karte zur Verwaltung von Benutzern und Fingerabdrücken direkt vom Dashboard aus — ohne die Integrationseinstellungen öffnen zu müssen.

![Lovelace-Karte](assets/card.png)

Von der Karte aus kannst du Benutzer hinzufügen, Fingerabdrücke registrieren oder löschen und die registrierten Fingerabdrücke jedes Benutzers auf einen Blick sehen.

Füge sie in YAML zu deinem Dashboard hinzu:

```yaml
type: custom:fingerprinted-card
```

> Die Karte wird beim Laden der Integration automatisch registriert — keine manuelle Ressourcenkonfiguration erforderlich.

---

## Entitäten

### Lesegerät

| Entität | Beschreibung |
| --- | --- |
| `event.<leser>_scan` | `matched` / `unmatched`. Attribute: `user_name`, `person_entity_id`, `user_id`, `finger`, `finger_id`, `confidence` |
| `event.<leser>_enrollment` | `scan` / `done` / `failed`, gleiche Attribute plus `scan_num` |
| `sensor.<leser>_last_user` | Letzter erkannter Benutzer |
| `sensor.<leser>_last_finger` | Letzter erkannter Finger |
| `sensor.<leser>_enrolled_fingerprints` | Anzahl der zugeordneten Fingerabdrücke |

### Benutzergeräte

Jeder Benutzer ist ein Gerät, das mit dem Leser verbunden ist. Hinzufügen, Umbenennen oder Entfernen eines Benutzers aktualisiert sein Gerät sofort.

| Entität | Beschreibung |
| --- | --- |
| `event.<benutzer>_fingerprint` | Nur Ereignisse dieses Benutzers: `matched`, `enrolled`, `enrollment_failed`. Attribute: `finger`, `finger_id`, `confidence` |
| `sensor.<benutzer>_enrolled_fingerprints` | Anzahl registrierter Fingerabdrücke. Attribute: Finger → Slot (z.B. `right_index: 3`) |
| `sensor.<benutzer>_fingerprints` | Lesbare Liste, z.B. `Linker Daumen, Rechter Zeigefinger` |
| `sensor.<benutzer>_last_scan` | Wann der Finger des Benutzers zuletzt übereinstimmte (nach Neustart gespeichert) |

Jeder registrierte Fingerabdruck ist ein untergeordnetes Gerät seines Benutzers („Rechter Zeigefinger", …), wird bei der Registrierung hinzugefügt und mit dem Fingerabdruck entfernt:

| Entität | Beschreibung |
| --- | --- |
| Slot (Diagnose) | Slotnummer (`finger_id`) am Leser |
| Letzte Übereinstimmung | Wann dieser Fingerabdruck zuletzt übereinstimmte, mit seiner `confidence` |

---

## Aktionen

`reader` ist das Lesegerät. Kann weggelassen werden, wenn nur ein Leser konfiguriert ist.

| Aktion | Felder |
| --- | --- |
| `fingerprinted.enroll` | `user` (Name, `person.*` oder Benutzer-ID), `finger`, `num_scans`, `timeout`, `replace`. Gibt `{finger_id}` zurück. Ein bereits registrierter Fingerabdruck wird abgelehnt, sofern nicht `replace: true`. |
| `fingerprinted.cancel_enroll` | — |
| `fingerprinted.delete` | `user` + `finger`, oder `finger_id` |
| `fingerprinted.delete_all` | `confirm: true` |
| `fingerprinted.led_control` | `state`, `color`, `speed`, `count` — nur R503-RGB und ähnliche (siehe unten) |

### LED-Steuerungsparameter

Nur Leser mit einer Aura-LED (R503-RGB und andere `fingerprint_grow`-Leser mit RGB-Unterstützung) stellen die Aktion `led_control` bereit. Ordne sie beim Einrichten dem Dienst `rgb` oder `aura_led_control` zu; lass sie für Leser ohne LED unmapped (R307, FPC2532, …).

| Parameter | Werte | Standard | Beschreibung |
| --- | --- | --- | --- |
| `state` | `breathing`, `flashing`, `always_on`, `always_off`, `gradual_on`, `gradual_off` | `flashing` | LED-Effekt |
| `color` | `red`, `blue`, `purple`, `green`, `yellow`, `cyan`, `white` | `blue` | Farbe |
| `speed` | 0–255 | 100 | Effektgeschwindigkeit |
| `count` | 0–255 | 0 | Wiederholungen; `0` = unendlich |

---

## Automatisierungsauslöser

Verwende die Fingerprinted-Auslöser (**Automatisierungseditor → Auslöser hinzufügen → Fingerprinted**) statt roher ESPHome-Ereignisse — sie filtern nach Benutzer, Finger und Leser und übertragen angereicherte Daten direkt auf `trigger.*`.

| Auslöser | Feuert wenn | Optionen (alle optional) |
| --- | --- | --- |
| `fingerprinted.matched` | Der Fingerabdruck eines registrierten Benutzers wird erkannt | `users`, `fingerprints`, `readers` |
| `fingerprinted.unknown_finger` | Ein Fingerabdruck wird nicht erkannt oder stimmt mit einem nicht zugewiesenen Slot überein | `readers` |
| `fingerprinted.enrolled` | Ein Fingerabdruck wurde registriert | `users`, `fingerprints`, `readers` |
| `fingerprinted.enrollment_failed` | Die Registrierung eines Fingerabdrucks schlägt fehl | `users`, `readers` |

`users` akzeptiert Benutzergeräte im Editor oder `person.alice` / einen Benutzernamen in YAML. Die Auslöserdaten stellen `trigger.user_name`, `trigger.person_entity_id`, `trigger.user_id`, `trigger.finger`, `trigger.finger_id`, `trigger.confidence` und `trigger.reader_device_id` bereit.

```yaml
# Entsperren wenn Alices Fingerabdruck übereinstimmt, an jedem Leser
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

Ein vorgefertigtes Blueprint für den häufigsten Fall — **eine Aktion ausführen, wenn ein Fingerabdruck gescannt wird** — ist im Repository enthalten und kann direkt importiert werden:

[![Blueprint importieren](https://my.home-assistant.io/badges/blueprint_import.svg)](https://my.home-assistant.io/redirect/blueprint_import/?blueprint_url=https%3A%2F%2Fgithub.com%2Fthe8tre%2Ffingerprinted%2Fblob%2Fmain%2Fblueprints%2Fautomation%2Ffingerprinted%2Ffingerprint_action.yaml)

## Automatisierungsbedingung

`fingerprinted.scanned_by` (**Automatisierungseditor → Bedingung hinzufügen → Fingerprinted**) prüft den Scan, der die Automatisierung ausgelöst hat, gegen `users` und/oder `fingerprints`. Beide sind optional; wenn beide gesetzt sind, muss der Scan beiden entsprechen. Damit kannst du innerhalb einer einzelnen Automatisierung nach Benutzer verzweigen:

![Bedingungseditor](assets/automation.png)

```yaml
# Bobs linker kleiner Finger: stille Panik (entsperren + Alarm)
# Bob normal: entsperren
# Alice dienstags morgens: entsperren
# Alle anderen: rote LED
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
              message: "Bob hat den Panikfinger benutzt"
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

## Lizenz

[MIT](LICENSE)
