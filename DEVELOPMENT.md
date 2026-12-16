# Developing Fingerprinted

## Prerequisites

- Docker Desktop, running.
- Python 3.14 for the tests.
- Visual Studio Code, optional, for debugging.

## Tests

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements_test.txt
.venv/bin/pytest -q
.venv/bin/ruff check . && .venv/bin/ruff format --check .
```

The tests run against a fake ESP reader, `tests/fake_esp.py`. It is built from
real captures in `tests/fixtures/`: ESPHome diagnostics, service schemas, bus
events and device logs. No hardware is needed.

## Run Home Assistant

```bash
scripts/develop          # same as: docker compose up
```

In VS Code you can also use **Tasks: Run Task → Run Home Assistant on port 8124**.

- The official `ghcr.io/home-assistant/home-assistant` image is used. The default
  version is set in `docker-compose.yml` and can be overridden:
  `HA_VERSION=2026.12.2 scripts/develop`.
- Ports default to **8124** (HA) and **5679** (debugpy), so this instance can
  run next to another dev instance on 8123/5678. Override with
  `HA_PORT=8123 DEBUGPY_PORT=5678 scripts/develop`. If you change the debugpy
  port, change it in `.vscode/launch.json` too.
- `config/` is mounted as the HA configuration, and
  `custom_components/fingerprinted` is mounted into it. After a code change,
  `docker compose restart` is enough.
- Open http://localhost:8124 and create the account.
- Logs: `docker compose logs -f`.
- Stop: Ctrl-C or `docker compose down`.

## Connect the ESP reader

Fingerprinted needs an ESP running `fingerprint_grow` that is already added to
the ESPHome integration of this dev instance.

1. Go to **Settings → Devices & services → Add integration → ESPHome** and
   enter the ESP's IP address (e.g. `192.168.1.50`, port 6053) and its API
   encryption key. With Docker Desktop, the container reaches your LAN.
2. Go to **Add integration → Fingerprinted**, pick the ESP, and check the
   proposed action and event mapping.
3. Add a user, then use **Manage fingers → Enroll a finger** and touch the sensor.

> [!WARNING]
> The ESP then also talks to your production Home Assistant. Both instances
> receive the reader's events, and both can send it actions: enrolling or
> deleting from one changes the reader for the other. Slots enrolled from the
> dev instance are unknown to production, and the other way round. Stop one of
> the two instances, or use a spare reader, while testing.

## Fake reader (no hardware)

`esphome/fake-reader.yaml` is a real ESPHome node built for the `host`
platform. It runs as a container, speaks the native API like the D1 mini, and
simulates the fingerprint sensor in software. It exposes the same API actions
(`enroll`, `cancel_enroll`, `delete`, `delete_all`, `rgb`) and fires the same
events with the same payloads as the captured device. Each scan takes about 3 s.

Two additional fake nodes are available:

| Profile | File | Simulates | Difference |
|---|---|---|---|
| `fake` | `fake-reader.yaml` | R503 capacitive | Full API, RGB LED, capacity 200 |
| `fake-r307` | `fake-reader-r307.yaml` | R307/ZFM-20 optical | No LED (`rgb` action absent), capacity 162 |
| `fake-sht` | `fake-sht31.yaml` | SHT3X-D temp+humidity | No fingerprint; temperature and humidity sensors only |

```bash
scripts/develop          # HA + all three fake nodes (fake, fake-r307, fake-sht)
# or individually:
docker compose --profile fake up
docker compose --profile fake-r307 up
docker compose --profile fake-sht up
```

The first start compiles each node, which takes about a minute. Builds are
cached in `esphome/.esphome/`.

### Adding a fake node to Home Assistant

Auto-discovery does not work: Docker Desktop's virtualized network blocks
mDNS between containers and the host. Add each node manually.

Get the container IPs:

```bash
scripts/fake-ips
# fake-finger (R503, RGB LED, capacity 200)      172.21.0.2:6053
# fake-finger-r307 (R307, no LED, capacity 162)  172.21.0.3:6053
# fake-sht31 (SHT3X-D, temperature + humidity)   172.21.0.4:6053
```

Then go to **Settings → Devices & services → Add integration → ESPHome**, enter
the IP and port `6053`. No encryption key is needed.

| Container | ESPHome name | Fingerprinted? |
|---|---|---|
| `fingerprinted-fake-reader` | `fake-finger` | Yes — pick it in **Add integration → Fingerprinted** |
| `fingerprinted-fake-reader-r307` | `fake-finger-r307` | Yes — pick it in **Add integration → Fingerprinted** |
| `fingerprinted-fake-sht31` | `fake-sht31` | No — temperature/humidity only |

After adding **fake-finger**:

1. Go to **Add integration → Fingerprinted** and pick **fake-finger
   (5/5 reader actions)**. The mapping defaults are already right.
2. Add a user, then enroll a finger from **Manage fingers** or with the
   `fingerprinted.enroll` action.

Drive the simulated sensor from the **fake-finger** device page:

| Entity | Use |
|---|---|
| Finger to touch (number) | Slot of the finger placed on the sensor. `0`, or any slot that isn't stored, is an unknown finger |
| Touch sensor (button) | Scan: `matched` if the slot is stored, `unmatched` otherwise |
| Match confidence (number) | Confidence sent with a match |
| Next enrollment (select) | `done`; `failed` ("scans do not match"); `hold`, where the user doesn't scan until **Start scanning**, to test cancel and timeout |
| Start scanning (button) | Releases a held enrollment |
| Stored slots, Fingerprint count, Aura LED (sensors) | What the reader holds, and the last LED command |

The R307 fake (`fake-finger-r307`) exposes the same controls minus the **Aura LED** sensor.

Slots 120 and 121 start filled with prints unknown to HA, like on the real
reader. Touching them raises the "Unassigned fingerprint" repair issue.

> [!NOTE]
> The fake keeps fingerprints in memory only. Restarting it forgets the prints
> enrolled since it started, while HA still has them mapped. After a restart,
> re-enroll, or use **Assign an existing slot**.

## Debug the integration

1. Home Assistant must be running (`scripts/develop`).
2. In VS Code, run the launch profile **debugpy: Attach Docker** (port 5679).

To debug a test, open the test file and run **pytest: current file**.

## Releasing

See [RELEASE.md](RELEASE.md).
