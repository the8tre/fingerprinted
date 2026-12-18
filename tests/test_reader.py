"""Runtime tests against the fake reader: enriched events, actions, sync."""

from __future__ import annotations

import asyncio

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import issue_registry as ir
import pytest
from pytest_homeassistant_custom_component.common import async_capture_events

from custom_components.fingerprinted.const import (
    CONF_FINGERS,
    DOMAIN,
    FINGERPRINTED_EVENT,
)

from .conftest import FakeFingerprintReader
from .fake_esp import load_captured_events

SCAN = "event.fingerprint_reader_scan"
ENROLLMENT = "event.fingerprint_reader_enrollment"
LAST_USER = "sensor.fingerprint_reader_last_user"
LAST_FINGER = "sensor.fingerprint_reader_last_finger"
ENROLLED = "sensor.fingerprint_reader_enrolled_fingerprints"


def _alice(entry):
    return next(iter(entry.subentries.values()))


async def test_touch_enrolled_finger(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Touching Alice's finger gives an enriched match."""
    events = async_capture_events(hass, FINGERPRINTED_EVENT)
    esp.touch(3)
    await hass.async_block_till_done()

    state = hass.states.get(SCAN)
    assert state.attributes["event_type"] == "matched"
    assert state.attributes["user_name"] == "Alice"
    assert state.attributes["finger"] == "right_index"
    assert state.attributes["finger_id"] == 3
    assert state.attributes["confidence"] == 97
    assert events[0].data["type"] == "matched"
    assert events[0].data["reader_device_id"] == loaded.runtime_data.device_id
    assert hass.states.get(LAST_USER).state == "Alice"
    assert hass.states.get(LAST_FINGER).state == "right_index"


async def test_touch_unknown_finger(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """A finger not on the reader → unmatched, without user data."""
    esp.touch(None)
    await hass.async_block_till_done()
    state = hass.states.get(SCAN)
    assert state.attributes["event_type"] == "unmatched"
    assert state.attributes["user_name"] is None
    assert state.attributes["finger_id"] is None


async def test_captured_payloads_replay(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Every captured bus event is accepted, confidence > 100 included."""
    events = async_capture_events(hass, FINGERPRINTED_EVENT)
    for captured in load_captured_events():
        data = dict(captured.get("data") or {}) | {"device_id": esp.device_id}
        hass.bus.async_fire(captured["event_type"], data)
    await hass.async_block_till_done()

    by_type = {e.data["type"]: e.data for e in events}
    assert set(by_type) == {
        "matched",
        "unmatched",
        "enrollment_failed",
        "enrollment_done",
        "enrollment_scan",
    }
    assert by_type["matched"]["finger_id"] == 120
    assert by_type["matched"]["confidence"] == 110
    assert by_type["enrollment_scan"]["scan_num"] == 1


async def test_other_device_ignored(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Same event name from another ESP is ignored."""
    events = async_capture_events(hass, FINGERPRINTED_EVENT)
    hass.bus.async_fire(
        f"esphome.{esp.entry.data['device_name'].replace('-', '_')}_finger_scan_matched",
        {"device_id": "someone-else", "finger_id": "3"},
    )
    await hass.async_block_till_done()
    assert not events


async def test_unknown_slot_issue_and_assign(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """A print enrolled outside HA raises a repair issue until assigned."""
    esp.touch(120)
    await hass.async_block_till_done()
    assert hass.states.get(SCAN).attributes["user_name"] is None
    issue_id = f"unknown_slot_{loaded.entry_id}_120"
    assert ir.async_get(hass).async_get_issue(DOMAIN, issue_id)

    loaded.runtime_data.async_assign(_alice(loaded).subentry_id, "left_thumb", 120)
    await hass.async_block_till_done()
    assert not ir.async_get(hass).async_get_issue(DOMAIN, issue_id)

    esp.touch(120)
    await hass.async_block_till_done()
    assert hass.states.get(SCAN).attributes["finger"] == "left_thumb"


async def test_enroll_then_touch(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Full loop: enroll action → reader scans → done → touch → Alice."""
    resp = await hass.services.async_call(
        DOMAIN,
        "enroll",
        {"user": "alice", "finger": "left_index", "num_scans": 2},
        blocking=True,
        return_response=True,
    )
    slot = resp["finger_id"]
    assert slot not in (3, 120, 121)
    assert slot in esp.slots
    assert ("enroll", {"finger_id": slot, "num_scans": 2}) in esp.calls
    assert _alice(loaded).data[CONF_FINGERS] == {"right_index": 3, "left_index": slot}
    await hass.async_block_till_done()
    enrollment = hass.states.get(ENROLLMENT).attributes
    assert enrollment["event_type"] == "done"
    assert enrollment["user_name"] == "Alice"
    assert enrollment["finger"] == "left_index"
    assert hass.states.get(ENROLLED).state == "2"

    esp.touch(slot)
    await hass.async_block_till_done()
    assert hass.states.get(SCAN).attributes["finger"] == "left_index"


async def test_enroll_scans_do_not_match(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Reader reports failure → action raises, mapping unchanged."""
    esp.enroll_outcome = "failed"
    with pytest.raises(HomeAssistantError, match="failed"):
        await hass.services.async_call(
            DOMAIN, "enroll", {"user": "Alice", "finger": "left_index"}, blocking=True
        )
    assert _alice(loaded).data[CONF_FINGERS] == {"right_index": 3}


async def test_enroll_without_num_scans(hass: HomeAssistant) -> None:
    """When CONF_ACTION_PARAMS marks enroll as finger_id-only, num_scans is not sent."""
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    from custom_components.fingerprinted.const import (
        CONF_ACTION_PARAMS,
        CONF_ACTIONS,
        CONF_CAPACITY,
        CONF_EVENTS,
    )

    from .conftest import ACTIONS, user_subentry
    from .fake_esp import DEVICE_NAME, EVENTS, SERVICES, FakeFingerprintReader

    # FPC2532-style enroll: only finger_id, no num_scans.
    fpc_enroll_desc = {
        "fields": {
            "finger_id": {
                "name": "finger_id",
                "required": True,
                "selector": {"number": {"mode": "box"}},
            }
        }
    }
    fpc_services = {**SERVICES, "enroll": fpc_enroll_desc}

    esp = FakeFingerprintReader(hass, slots={3, 120, 121}, services=fpc_services)
    esp.install()

    # Patch _svc_enroll to accept finger_id only (like FPC2532 would).
    async def _fpc_enroll(finger_id: int) -> None:
        esp._enroll_slot = finger_id
        esp._enrollment = hass.async_create_task(
            esp._run_enrollment(finger_id, 1, esp.enroll_outcome)
        )

    esp._svc_enroll = _fpc_enroll

    entry = MockConfigEntry(
        domain=DOMAIN,
        title="FPC Reader",
        unique_id=esp.device_id,
        data={
            "esphome_entry_id": esp.entry.entry_id,
            "esphome_device_id": esp.device_id,
            "device_name": DEVICE_NAME,
        },
        options={
            CONF_ACTIONS: ACTIONS,
            CONF_ACTION_PARAMS: {"enroll": ["finger_id"]},
            CONF_EVENTS: EVENTS,
            CONF_CAPACITY: 200,
        },
        subentries_data=[user_subentry("Alice", {"right_index": 3})],
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    await hass.services.async_call(
        DOMAIN, "enroll", {"user": "Alice", "finger": "left_index"}, blocking=True
    )
    enroll_calls = [d for name, d in esp.calls if name == "enroll"]
    assert enroll_calls, "enroll was not called"
    assert all("num_scans" not in d for d in enroll_calls)


async def test_enroll_cancelled(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """cancel_enroll while the user hasn't scanned ends the enroll action."""
    esp.enroll_outcome = "hold"
    task = hass.async_create_task(
        hass.services.async_call(
            DOMAIN, "enroll", {"user": "Alice", "finger": "left_index"}, blocking=True
        )
    )
    for _ in range(5):
        await asyncio.sleep(0)  # let the enroll call reach the reader
    await hass.services.async_call(DOMAIN, "cancel_enroll", {}, blocking=True)
    with pytest.raises(HomeAssistantError, match="ancel|failed"):
        await task
    assert _alice(loaded).data[CONF_FINGERS] == {"right_index": 3}


async def test_enroll_timeout_cancels_on_reader(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """No scan within the timeout → cancel_enroll is sent to the ESP."""
    esp.enroll_outcome = "hold"
    reader = loaded.runtime_data
    with pytest.raises(HomeAssistantError, match="timed out"):
        await reader.async_enroll(
            _alice(loaded).subentry_id, "left_index", timeout=0.05
        )
    assert ("cancel_enroll", {}) in esp.calls


async def test_delete_action(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Delete by user+finger removes it on the reader once."""
    await hass.services.async_call(
        DOMAIN, "delete", {"user": "Alice", "finger": "right_index"}, blocking=True
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    assert [c for c in esp.calls if c[0] == "delete"] == [("delete", {"finger_id": 3})]
    assert 3 not in esp.slots
    assert _alice(loaded).data[CONF_FINGERS] == {}


async def test_remove_user_deletes_on_reader(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Removing a user deletes their prints on the reader."""
    hass.config_entries.async_remove_subentry(loaded, _alice(loaded).subentry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert 3 not in esp.slots
    assert {120, 121} <= esp.slots
    assert loaded.runtime_data.index == {}


async def test_led_control(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """LED names map to fingerprint_grow codes on the `rgb` action."""
    await hass.services.async_call(
        DOMAIN,
        "led_control",
        {"state": "flashing", "color": "red", "count": 2},
        blocking=True,
    )
    assert esp.led == {"state": 2, "color": 1, "speed": 100, "count": 2}


async def test_led_control_defaults(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Only a color is needed: state defaults to flashing."""
    await hass.services.async_call(
        DOMAIN, "led_control", {"color": "green", "count": 3}, blocking=True
    )
    assert esp.led == {"state": 2, "color": 4, "speed": 100, "count": 3}


async def test_delete_all(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """delete_all wipes the reader once and clears mappings."""
    await hass.services.async_call(
        DOMAIN, "delete_all", {"confirm": True}, blocking=True
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    assert [c[0] for c in esp.calls] == ["delete_all"]
    assert esp.slots == set()
    assert loaded.runtime_data.index == {}


async def test_enroll_skips_slot_seen_with_unknown_print(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """A slot that matched an unknown print is never overwritten."""
    esp.slots.add(1)  # enrolled outside HA
    esp.touch(1)
    await hass.async_block_till_done()
    resp = await hass.services.async_call(
        DOMAIN,
        "enroll",
        {"user": "Alice", "finger": "left_index"},
        blocking=True,
        return_response=True,
    )
    assert resp["finger_id"] == 2


async def test_reader_targeted_by_device(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """`reader` accepts the reader device; a foreign device is rejected."""
    await hass.services.async_call(
        DOMAIN,
        "led_control",
        {"reader": loaded.runtime_data.device_id, "state": "always_on"},
        blocking=True,
    )
    assert esp.led["state"] == 3
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            DOMAIN,
            "led_control",
            {"reader": esp.device_id, "state": "always_on"},
            blocking=True,
        )


async def test_enroll_rejects_enrolled_finger(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """The enroll action refuses a finger the user already has."""
    with pytest.raises(ServiceValidationError) as err:
        await hass.services.async_call(
            DOMAIN, "enroll", {"user": "Alice", "finger": "right_index"}, blocking=True
        )
    assert err.value.translation_key == "finger_already_enrolled"
    assert not esp.calls  # nothing sent to the reader


async def test_enroll_replace_reuses_slot(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """With replace, an enrolled finger is enrolled again in the same slot."""
    response = await hass.services.async_call(
        DOMAIN,
        "enroll",
        {"user": "Alice", "finger": "right_index", "replace": True},
        blocking=True,
        return_response=True,
    )
    assert response == {"finger_id": 3}


async def test_list_users(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """list_users returns all users with their enrolled fingers."""
    result = await hass.services.async_call(
        DOMAIN,
        "list_users",
        {},
        blocking=True,
        return_response=True,
    )
    assert result["reader_name"] == "Fingerprint reader"
    users = result["users"]
    assert len(users) == 1
    alice = users[0]
    assert alice["user_name"] == "Alice"
    assert alice["person_entity_id"] is None
    assert alice["fingers"] == [{"finger": "right_index", "finger_id": 3}]
