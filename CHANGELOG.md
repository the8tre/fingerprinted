# Changelog

## [1.2.1]

### Changed
- Lovelace card: User sorting and left/right layout for fingers.

## [1.2.0]

### Added
- **Delete all fingerprints** option in the reader's settings menu (only shown when the reader supports it). Requires typing a confirmation word to proceed. Localized: DELETE / SUPPRIMER / LÖSCHEN.

## [1.1.0] 

### Added
- **FPC2532 support** via [`fingerprint_FPC2532`](https://github.com/luigi-pi/fingerprint_fpc2532): the integration detects which parameters each reader's enroll service actually declares and skips `num_scans` for readers that don't accept it.
- **Capacity presets** in the setup dialog: a dropdown lists known models (R503/R503-RGB 200, R503S 150, R307 1000, ZFM-20 162, FPC2532 30) while still accepting a custom number.
- **Supported readers** section in all READMEs (en/fr/de) with a table of known models and ESPHome components.
- **LED control parameters** documented in all READMEs.
- Fake ESPHome node for FPC2532 (`esphome/fake-reader-fpc2532.yaml`) for local development.

### Changed
- Trigger and condition option key renamed `fingers` → `fingerprints` (e.g. `fingerprinted.matched` options now use `fingerprints: [right_index]`).
- Enroll dialog hides the *Number of scans* slider for readers that don't support it.
- Lovelace card: enroll button label changed to *New fingerprint* (en) / *Nouvelle empreinte* (fr) / *Neuer Fingerabdruck* (de).
- Fake R503 ESPHome node renamed `fake-finger` → `fake-finger-r503`.

### Migration note
If you have YAML automations that use the `fingers` option on a `fingerprinted.matched`, `fingerprinted.enrolled`, or `fingerprinted.scanned_by` trigger/condition, rename the key to `fingerprints`.

---

## [1.0.1] - 2026-12-14

### Fixed
- Manifest corrections (categories, domain).

### Added
- French and German READMEs.

---

## [1.0.0] - 2026-12-10

Initial release.

- ESPHome fingerprint reader integration with per-user and per-finger devices.
- Automation triggers (`matched`, `unknown_finger`, `enrolled`, `enrollment_failed`) and `scanned_by` condition.
- Enroll, delete, delete_all, and LED control actions.
- Lovelace card for managing users and fingerprints from the dashboard.
- French and German translations.
- HACS-compatible custom repository.
