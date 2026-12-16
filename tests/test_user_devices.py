"""Each user is a device linked to the reader."""

from __future__ import annotations

from homeassistant.config_entries import SOURCE_RECONFIGURE, SOURCE_USER, ConfigSubentry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er
from pytest_homeassistant_custom_component.common import async_capture_events

from custom_components.fingerprinted.const import (
    CONF_USER_NAME,
    DOMAIN,
    FINGERPRINTED_EVENT,
    SUBENTRY_USER,
)

from .conftest import FakeFingerprintReader, user_subentry

ALICE_ENROLLED = "sensor.alice_enrolled_fingerprints"
ALICE_FINGERS = "sensor.alice_fingerprints"
ALICE_LAST_SCAN = "sensor.alice_last_scan"
ALICE_EVENT = "event.alice_fingerprint"


def _alice(entry):
    return next(iter(entry.subentries.values()))


async def test_user_device_linked_to_reader(hass: HomeAssistant, loaded) -> None:
    """Alice gets a device, via the reader, owned by her subentry."""
    dev_reg = dr.async_get(hass)
    sub = _alice(loaded)
    device = dev_reg.async_get_device_by_identifier(
        (DOMAIN, sub.subentry_id), loaded.entry_id
    )
    assert device.name == "Alice"
    assert device.model == "Fingerprint user"
    assert device.via_device_id == loaded.runtime_data.device_id
    assert device.config_entry_id == loaded.entry_id
    assert device.config_subentry_id == sub.subentry_id

    entities = {
        e.entity_id for e in er.async_entries_for_device(er.async_get(hass), device.id)
    }
    assert entities == {ALICE_ENROLLED, ALICE_FINGERS, ALICE_LAST_SCAN, ALICE_EVENT}


async def test_user_sensors(hass: HomeAssistant, loaded) -> None:
    """Enrolled count with finger → slot attributes, and a readable list."""
    state = hass.states.get(ALICE_ENROLLED)
    assert state.state == "1"
    assert state.attributes["right_index"] == 3
    assert hass.states.get(ALICE_FINGERS).state == "Right index"


async def test_user_event_and_last_scan(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Alice's match fires her event; other prints don't."""
    esp.touch(120)  # unknown print
    await hass.async_block_till_done()
    assert hass.states.get(ALICE_EVENT).state == "unknown"

    esp.touch(3)
    await hass.async_block_till_done()
    state = hass.states.get(ALICE_EVENT)
    assert state.attributes["event_type"] == "matched"
    assert state.attributes["finger"] == "right_index"
    assert state.attributes["confidence"] == 97
    last = hass.states.get(ALICE_LAST_SCAN)
    assert last.state not in ("unknown", "unavailable")
    assert last.attributes["finger"] == "right_index"


async def test_enroll_updates_user_device(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Enrolling a finger shows on Alice's device and fires `enrolled`."""
    await hass.services.async_call(
        DOMAIN, "enroll", {"user": "Alice", "finger": "left_thumb"}, blocking=True
    )
    await hass.async_block_till_done()
    assert hass.states.get(ALICE_ENROLLED).state == "2"
    assert hass.states.get(ALICE_FINGERS).state == "Left thumb, Right index"
    event = hass.states.get(ALICE_EVENT).attributes
    assert event["event_type"] == "enrolled"
    assert event["finger"] == "left_thumb"


async def test_new_user_gets_device_without_reload(hass: HomeAssistant, loaded) -> None:
    """Adding a user creates its device and entities right away."""
    result = await hass.config_entries.subentries.async_init(
        (loaded.entry_id, SUBENTRY_USER), context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"next_step_id": "name"}
    )
    await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"name": "Bob"}
    )
    await hass.async_block_till_done()
    assert hass.states.get("sensor.bob_enrolled_fingerprints").state == "0"
    assert hass.states.get("sensor.bob_fingerprints").state == "None"
    # Alice untouched, not duplicated
    assert len(hass.states.async_entity_ids("event")) == 4  # 2 reader + 2 users


async def test_rename_user_renames_device(hass: HomeAssistant, loaded) -> None:
    """Renaming a user follows on the device name."""
    sub = _alice(loaded)
    result = await hass.config_entries.subentries.async_init(
        (loaded.entry_id, SUBENTRY_USER),
        context={"source": SOURCE_RECONFIGURE, "subentry_id": sub.subentry_id},
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"next_step_id": "rename"}
    )
    await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"name": "Alicia"}
    )
    await hass.async_block_till_done()
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, sub.subentry_id), loaded.entry_id
    )
    assert device.name == "Alicia"


async def test_remove_user_removes_device(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Removing a user removes the device and its entities."""
    sub = _alice(loaded)
    hass.config_entries.async_remove_subentry(loaded, sub.subentry_id)
    await hass.async_block_till_done(wait_background_tasks=True)
    assert (
        dr.async_get(hass).async_get_device_by_identifier(
            (DOMAIN, sub.subentry_id), loaded.entry_id
        )
        is None
    )
    assert hass.states.get(ALICE_ENROLLED) is None
    assert hass.states.get(ALICE_EVENT) is None


def _children(hass: HomeAssistant, entry, sub) -> dict[str, dr.ChildDeviceEntry]:
    dev_reg = dr.async_get(hass)
    user = dev_reg.async_get_device_by_identifier(
        (DOMAIN, sub.subentry_id), entry.entry_id
    )
    return {c.name: c for c in dr.async_entries_for_parent_device(dev_reg, user.id)}


def _finger_entities(hass: HomeAssistant, device_id: str) -> dict[str, str]:
    """translation_key → entity_id of a finger device."""
    return {
        e.translation_key: e.entity_id
        for e in er.async_entries_for_device(er.async_get(hass), device_id)
    }


async def test_fingers_are_child_devices(hass: HomeAssistant, loaded) -> None:
    """Each enrolled finger is a child device of the user, in the user's subentry."""
    sub = _alice(loaded)
    children = _children(hass, loaded, sub)
    assert set(children) == {"Right index"}
    child = children["Right index"]
    assert child.config_subentry_id == sub.subentry_id

    ids = _finger_entities(hass, child.id)
    assert set(ids) == {"finger_slot", "finger_last_match"}
    assert hass.states.get(ids["finger_slot"]).state == "3"


async def test_finger_last_match(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """A match updates that finger's last match only."""
    child = _children(hass, loaded, _alice(loaded))["Right index"]
    last_match = _finger_entities(hass, child.id)["finger_last_match"]
    assert hass.states.get(last_match).state == "unknown"
    esp.touch(3)
    await hass.async_block_till_done()
    state = hass.states.get(last_match)
    assert state.state != "unknown"
    assert state.attributes["confidence"] == 97


async def test_enroll_and_remove_finger_device(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Enrolling adds a finger device; removing the finger removes it."""
    sub = _alice(loaded)
    await hass.services.async_call(
        DOMAIN, "enroll", {"user": "Alice", "finger": "left_thumb"}, blocking=True
    )
    await hass.async_block_till_done()
    children = _children(hass, loaded, sub)
    assert set(children) == {"Right index", "Left thumb"}
    slot_entity = _finger_entities(hass, children["Left thumb"].id)["finger_slot"]
    assert hass.states.get(slot_entity).state == "1"

    await hass.services.async_call(
        DOMAIN, "delete", {"user": "Alice", "finger": "left_thumb"}, blocking=True
    )
    await hass.async_block_till_done(wait_background_tasks=True)
    assert set(_children(hass, loaded, sub)) == {"Right index"}
    assert hass.states.get(slot_entity) is None

    # Re-enrolling the same finger brings its device back.
    await hass.services.async_call(
        DOMAIN, "enroll", {"user": "Alice", "finger": "left_thumb"}, blocking=True
    )
    await hass.async_block_till_done()
    assert set(_children(hass, loaded, sub)) == {"Right index", "Left thumb"}


async def test_person_user_follows_person_rename(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """A person-linked user takes the person's new name: user, device, events."""
    hass.states.async_set("person.bob", "home", {"friendly_name": "Bob"})
    hass.config_entries.async_add_subentry(
        loaded,
        ConfigSubentry(**user_subentry("Bob", {"left_thumb": 120}, "person.bob")),
    )
    await hass.async_block_till_done()
    sub_id = next(s.subentry_id for s in loaded.subentries.values() if s.title == "Bob")

    hass.states.async_set("person.bob", "home", {"friendly_name": "Robert"})
    await hass.async_block_till_done()

    sub = loaded.subentries[sub_id]
    assert sub.title == "Robert"
    assert sub.data[CONF_USER_NAME] == "Robert"
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, sub_id), loaded.entry_id
    )
    assert device is not None and device.name == "Robert"
    events = async_capture_events(hass, FINGERPRINTED_EVENT)
    esp.touch(120)
    await hass.async_block_till_done()
    assert events[-1].data["user_name"] == "Robert"

    # Unrelated state changes and plain-name users are left alone.
    hass.states.async_set("person.other", "home", {"friendly_name": "Zed"})
    await hass.async_block_till_done()
    assert "Alice" in {s.title for s in loaded.subentries.values()}


async def test_person_deleted_disables_user_device(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Deleting a linked person disables the fingerprinted user device."""
    hass.states.async_set("person.bob", "home", {"friendly_name": "Bob"})
    hass.config_entries.async_add_subentry(
        loaded,
        ConfigSubentry(**user_subentry("Bob", {"left_thumb": 120}, "person.bob")),
    )
    await hass.async_block_till_done()
    sub_id = next(s.subentry_id for s in loaded.subentries.values() if s.title == "Bob")

    # Person entity removed (new_state=None).
    hass.states.async_remove("person.bob")
    await hass.async_block_till_done()

    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, sub_id), loaded.entry_id
    )
    assert device is not None
    assert device.disabled_by == dr.DeviceEntryDisabler.INTEGRATION


async def test_person_renamed_while_stopped(
    hass: HomeAssistant, reader_entry, esp: FakeFingerprintReader
) -> None:
    """At setup, users catch up with persons renamed in the meantime."""
    hass.states.async_set("person.bob", "home", {"friendly_name": "Robert"})
    reader_entry.add_to_hass(hass)
    hass.config_entries.async_add_subentry(
        reader_entry, ConfigSubentry(**user_subentry("Bob", {}, "person.bob"))
    )
    assert await hass.config_entries.async_setup(reader_entry.entry_id)
    await hass.async_block_till_done()
    assert "Robert" in {s.title for s in reader_entry.subentries.values()}


async def test_remove_finger_device_from_ui(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Removing a finger child device from the UI deletes it from subentry data."""
    from custom_components.fingerprinted import async_remove_config_entry_device

    sub = next(s for s in loaded.subentries.values() if s.title == "Alice")
    finger = next(iter(sub.data["fingers"]))
    dev_reg = dr.async_get(hass)
    finger_device = dev_reg.async_get_child_device_by_identifier(
        (DOMAIN, f"{sub.subentry_id}_{finger}"), loaded.entry_id
    )
    assert finger_device is not None

    result = await async_remove_config_entry_device(hass, loaded, finger_device)
    assert result is True

    sub = loaded.subentries[sub.subentry_id]
    assert finger not in sub.data.get("fingers", {})


async def test_remove_user_device_from_ui_rejected(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Removing a user (non-finger) device is rejected."""
    from custom_components.fingerprinted import async_remove_config_entry_device

    sub = next(s for s in loaded.subentries.values() if s.title == "Alice")
    dev_reg = dr.async_get(hass)
    user_device = dev_reg.async_get_device_by_identifier(
        (DOMAIN, sub.subentry_id), loaded.entry_id
    )
    assert user_device is not None

    result = await async_remove_config_entry_device(hass, loaded, user_device)
    assert result is False
