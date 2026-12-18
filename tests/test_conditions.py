"""Fingerprinted automation condition: fingerprinted.scanned_by."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers import condition, device_registry as dr
from homeassistant.helpers.condition import async_get_all_descriptions
from homeassistant.setup import async_setup_component
import pytest
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_capture_events,
)

from custom_components.fingerprinted.const import DOMAIN, FINGERPRINTED_EVENT

from .conftest import FakeFingerprintReader, user_subentry

FIRED = "test_condition_branch"


@pytest.fixture
def reader_entry(reader_entry: MockConfigEntry) -> MockConfigEntry:
    """Two users: Alice (right index 3, left little 121), Bob (right thumb 120)."""
    return MockConfigEntry(
        domain=reader_entry.domain,
        title=reader_entry.title,
        unique_id=reader_entry.unique_id,
        data=dict(reader_entry.data),
        options=dict(reader_entry.options),
        subentries_data=[
            user_subentry("Alice", {"right_index": 3, "left_little": 121}),
            user_subentry("Bob", {"right_thumb": 120}, person="person.bob"),
        ],
    )


def _branch(name: str, options: dict[str, Any]) -> dict[str, Any]:
    return {
        "conditions": [{"condition": f"{DOMAIN}.scanned_by", "options": options}],
        "sequence": [{"event": FIRED, "event_data": {"branch": name}}],
    }


async def _automation(
    hass: HomeAssistant, branches: list[dict[str, Any]], trigger: dict[str, Any]
) -> list:
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": {
                "triggers": [trigger],
                "actions": [
                    {
                        "choose": branches,
                        "default": [
                            {"event": FIRED, "event_data": {"branch": "default"}}
                        ],
                    }
                ],
            }
        },
    )
    await hass.async_block_till_done()
    return async_capture_events(hass, FIRED)


def _user_device(hass: HomeAssistant, entry: MockConfigEntry, title: str) -> str:
    sub = next(s for s in entry.subentries.values() if s.title == title)
    device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, sub.subentry_id), entry.entry_id
    )
    assert device is not None
    return device.id


async def _scan(hass: HomeAssistant, esp: FakeFingerprintReader, slot) -> None:
    esp.touch(slot)
    await hass.async_block_till_done()


async def test_branch_per_user_and_finger(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """One trigger, branches per user (device picker, person, name) and finger."""
    alice = _user_device(hass, loaded, "Alice")
    fired = await _automation(
        hass,
        [
            _branch("alice_panic", {"users": [alice], "fingerprints": ["left_little"]}),
            _branch("alice", {"users": [alice]}),
            _branch("bob", {"users": ["person.bob"]}),
        ],
        {"trigger": f"{DOMAIN}.matched"},
    )
    for slot in (3, 121, 120):
        await _scan(hass, esp, slot)
    assert [e.data["branch"] for e in fired] == ["alice", "alice_panic", "bob"]


async def test_name_and_finger_only(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Names are case-insensitive; a fingers-only condition matches any user."""
    fired = await _automation(
        hass,
        [
            _branch("thumb", {"fingerprints": ["right_thumb"]}),
            _branch("alice", {"users": ["alice"]}),
        ],
        {"trigger": f"{DOMAIN}.matched"},
    )
    for slot in (120, 3):
        await _scan(hass, esp, slot)
    assert [e.data["branch"] for e in fired] == ["thumb", "alice"]


async def test_unknown_finger_is_false(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Scans without a user never pass, even with no users/fingers set."""
    fired = await _automation(
        hass, [_branch("any", {})], {"trigger": f"{DOMAIN}.unknown_finger"}
    )
    await _scan(hass, esp, None)
    assert [e.data["branch"] for e in fired] == ["default"]


async def test_event_trigger_supported(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Also works after an event trigger on fingerprinted_event."""
    fired = await _automation(
        hass,
        [_branch("bob", {"users": ["Bob"]})],
        {
            "trigger": "event",
            "event_type": FINGERPRINTED_EVENT,
            "event_data": {"type": "matched"},
        },
    )
    await _scan(hass, esp, 120)
    assert [e.data["branch"] for e in fired] == ["bob"]


async def test_other_trigger_is_false(hass: HomeAssistant, loaded) -> None:
    """Not started by a fingerprint scan: the condition is false, no error."""
    fired = await _automation(
        hass, [_branch("any", {})], {"trigger": "event", "event_type": "other"}
    )
    hass.bus.async_fire("other")
    await hass.async_block_till_done()
    assert [e.data["branch"] for e in fired] == ["default"]


async def test_invalid_finger_rejected(hass: HomeAssistant, loaded) -> None:
    """An unknown finger name is a config error."""
    await _automation(
        hass,
        [_branch("x", {"fingerprints": ["pinky"]})],
        {"trigger": f"{DOMAIN}.matched"},
    )
    state = hass.states.get("automation.unnamed")
    assert state is None or state.state == "unavailable"


async def test_condition_descriptions_load(hass: HomeAssistant, loaded) -> None:
    """conditions.yaml parses with HA's own schema, so the editor lists it."""
    descriptions = await async_get_all_descriptions(hass)
    desc = descriptions[f"{DOMAIN}.scanned_by"]
    assert desc is not None
    assert (
        "right_index" in desc["fields"]["fingerprints"]["selector"]["select"]["options"]
    )


async def test_false_without_scan(hass: HomeAssistant, loaded) -> None:
    """No scan to check is False, never None: HA treats None as a pass."""
    config = await condition.async_validate_condition_config(
        hass, {"condition": f"{DOMAIN}.scanned_by", "options": {"users": ["Bob"]}}
    )
    checker = await condition.async_from_config(hass, config)
    await checker.async_setup()
    assert checker.async_check() is False
    assert checker.async_check(variables={"trigger": {"platform": "event"}}) is False
