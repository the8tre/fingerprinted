"""Fake ESPHome node with a fingerprint_grow reader, built from real captures.

Fixtures (tests/fixtures/, see README.md there):
- d1_mini_esphome_diagnostics.json  ESPHome diagnostics → config entry + device info
- d1_mini_api_actions.json          GET /api/services → API action schemas
- d1_mini_bus_events.yml            Captured esphome.* events → payload shapes
- d1_mini_device_logs.txt           ESP DEBUG logs → behaviour modelled below

Behaviour reproduced from the logs:
- An API action call returns at once; the reader then works on its own.
- Enrollment: one `enrollment_scan` per image (~3 s apart on the real device),
  then `enrollment_done`, or `enrollment_failed` ("Scans do not match").
- cancel_enroll ends the enrollment with no further scans → `enrollment_failed`
  (assumed: the log only shows "Finished enrollment").
- Scan: `finger_scan_matched` {finger_id, confidence} for a stored slot,
  `finger_scan_unmatched` (no data) otherwise. Confidence is not a percentage
  (captured up to 110).
- Event data values are strings; HA adds `device_id`.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
import json
from pathlib import Path
from typing import Any

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.service import async_set_service_schema
from pytest_homeassistant_custom_component.common import MockConfigEntry
import yaml

FIXTURES = Path(__file__).parent / "fixtures"
DIAGNOSTICS_FILE = FIXTURES / "d1_mini_esphome_diagnostics.json"
API_ACTIONS_FILE = FIXTURES / "d1_mini_api_actions.json"
BUS_EVENTS_FILE = FIXTURES / "d1_mini_bus_events.yml"


def _load_diagnostics() -> dict[str, Any]:
    return json.loads(DIAGNOSTICS_FILE.read_text())["data"]


def load_captured_events() -> list[dict[str, Any]]:
    """Captured bus events (event_type, data, ...), in capture order."""
    text = BUS_EVENTS_FILE.read_text()
    docs = [d for d in text.split("\nevent_type:") if d.strip()]
    return [
        yaml.safe_load(d if i == 0 else "event_type:" + d) for i, d in enumerate(docs)
    ]


def _load_event_templates() -> dict[str, list[str]]:
    """Event type → data keys (without device_id)."""
    return {
        e["event_type"]: [k for k in (e.get("data") or {}) if k != "device_id"]
        for e in load_captured_events()
    }


DIAGNOSTICS = _load_diagnostics()
ENTRY_CONFIG = DIAGNOSTICS["config"]
DEVICE_INFO = DIAGNOSTICS["storage_data"]["device_info"]
DEVICE_NAME: str = ENTRY_CONFIG["data"]["device_name"]
PREFIX = DEVICE_NAME.replace("-", "_")
SERVICES: dict[str, dict[str, Any]] = {
    name.removeprefix(f"{PREFIX}_"): desc
    for name, desc in json.loads(API_ACTIONS_FILE.read_text())["services"].items()
}
EVENT_TEMPLATES = _load_event_templates()

EVENT_SUFFIX = {
    "matched": "finger_scan_matched",
    "unmatched": "finger_scan_unmatched",
    "enrollment_scan": "enrollment_scan",
    "enrollment_done": "enrollment_done",
    "enrollment_failed": "enrollment_failed",
}
EVENTS = {kind: f"esphome.{PREFIX}_{suffix}" for kind, suffix in EVENT_SUFFIX.items()}


@dataclass
class FakeFingerprintReader:
    """In-memory fingerprint_grow reader behind a fake ESPHome node."""

    hass: HomeAssistant
    slots: set[int] = field(default_factory=set)
    # Node identity; defaults come from the captured diagnostics.
    device_name: str = DEVICE_NAME
    title: str = ENTRY_CONFIG["title"]
    mac: str = "00:00:00:00:00:01"  # real MAC not reused
    # API actions to expose (suffix → schema); None = the captured ones.
    services: dict[str, dict[str, Any]] | None = None
    # ESPHome only registers a node's actions while it is connected.
    online: bool = True
    scan_delay: float = 0.0
    confidence: int = 97
    # Next enrollment outcome: "done", "failed" (scans don't match) or "hold"
    # (wait for finish_enrollment / cancel_enroll, like a user not touching it).
    enroll_outcome: str = "done"
    calls: list[tuple[str, dict[str, Any]]] = field(default_factory=list)
    led: dict[str, int] | None = None
    entry: MockConfigEntry | None = None
    device_id: str = ""
    _enrollment: asyncio.Task[None] | None = None
    _release: asyncio.Event = field(default_factory=asyncio.Event)
    _enroll_slot: int | None = None

    # ---- install -------------------------------------------------------

    @property
    def prefix(self) -> str:
        """Service/event prefix ESPHome derives from the node name."""
        return self.device_name.replace("-", "_")

    @property
    def events(self) -> dict[str, str]:
        """Conventional event names for this node."""
        return {k: f"esphome.{self.prefix}_{v}" for k, v in EVENT_SUFFIX.items()}

    def install(self) -> FakeFingerprintReader:
        """Add the ESPHome config entry, device and API actions to hass."""
        data = {k: v for k, v in ENTRY_CONFIG["data"].items() if k != "noise_psk"}
        data["device_name"] = self.device_name
        self.entry = MockConfigEntry(
            domain="esphome",
            title=self.title,
            unique_id=self.mac,
            data=data,
            options=ENTRY_CONFIG["options"],
        )
        self.entry.add_to_hass(self.hass)
        device = dr.async_get(self.hass).async_get_or_create(
            config_entry_id=self.entry.entry_id,
            connections={(dr.CONNECTION_NETWORK_MAC, self.mac)},
            name=self.title,
            manufacturer=DEVICE_INFO["manufacturer"],
            model=DEVICE_INFO["model"],
            sw_version=DEVICE_INFO["esphome_version"],
        )
        self.device_id = device.id
        if self.online:
            self.connect()
        return self

    def connect(self) -> None:
        """Register the node's API actions, as ESPHome does on connect."""
        services = SERVICES if self.services is None else self.services
        for name, desc in services.items():
            self.hass.services.async_register(
                "esphome", f"{self.prefix}_{name}", self._handler(name)
            )
            async_set_service_schema(
                self.hass, "esphome", f"{self.prefix}_{name}", desc
            )

    def _handler(self, name: str):
        async def handle(call: ServiceCall) -> None:
            data = dict(call.data)
            self.calls.append((name, data))
            if svc := getattr(self, f"_svc_{name}", None):
                await svc(**data)

        return handle

    # ---- API actions (ESP side) ----------------------------------------

    async def _svc_enroll(self, finger_id: int, num_scans: int) -> None:
        if self._enrollment and not self._enrollment.done():
            self._enrollment.cancel()
        self._release = asyncio.Event()
        self._enroll_slot = finger_id
        self._enrollment = self.hass.async_create_task(
            self._run_enrollment(finger_id, num_scans, self.enroll_outcome)
        )

    async def _svc_cancel_enroll(self) -> None:
        if self._enrollment and not self._enrollment.done():
            self._enrollment.cancel()
            self.fire("enrollment_failed", finger_id=self._enroll_slot)

    async def _svc_delete(self, finger_id: int) -> None:
        self.slots.discard(finger_id)

    async def _svc_delete_all(self) -> None:
        self.slots.clear()

    async def _svc_rgb(self, state: int, speed: int, color: int, count: int) -> None:
        self.led = {"state": state, "speed": speed, "color": color, "count": count}

    async def _run_enrollment(self, slot: int, num_scans: int, outcome: str) -> None:
        if outcome == "hold":
            await self._release.wait()
            outcome = "done"
        for scan in range(1, num_scans + 1):
            await asyncio.sleep(self.scan_delay)
            self.fire("enrollment_scan", finger_id=slot, scan_num=scan)
        await asyncio.sleep(self.scan_delay)
        if outcome == "failed":
            self.fire("enrollment_failed", finger_id=slot)
            return
        self.slots.add(slot)
        self.fire("enrollment_done", finger_id=slot)

    # ---- test controls (finger side) -----------------------------------

    def touch(self, slot: int | None) -> None:
        """Put a finger on the sensor: a stored slot, or None/unknown."""
        if slot is not None and slot in self.slots:
            self.fire("matched", finger_id=slot, confidence=self.confidence)
        else:
            self.fire("unmatched")

    def finish_enrollment(self) -> None:
        """Let a held enrollment proceed (user starts scanning)."""
        self._release.set()

    def fire(self, kind: str, **values: Any) -> None:
        """Fire an event shaped like the captured one (string values)."""
        event_type = self.events[kind]
        keys = EVENT_TEMPLATES.get(event_type, list(values))
        data = {"device_id": self.device_id}
        data |= {k: str(values[k]) for k in keys if k in values}
        self.hass.bus.async_fire(event_type, data)
