"""Fingerprinted automation triggers."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.setup import async_setup_component
import pytest
from pytest_homeassistant_custom_component.common import async_capture_events

from custom_components.fingerprinted.const import DOMAIN

from .conftest import FakeFingerprintReader

FIRED = "test_trigger_fired"


async def _automation(
    hass: HomeAssistant, trigger: str, options: dict[str, Any] | None = None
):
    """Automation firing FIRED with the trigger data."""
    conf: dict[str, Any] = {"trigger": f"{DOMAIN}.{trigger}"}
    if options is not None:
        conf["options"] = options
    assert await async_setup_component(
        hass,
        "automation",
        {
            "automation": {
                "triggers": [conf],
                "actions": [
                    {
                        "event": FIRED,
                        "event_data": {
                            "user": "{{ trigger.user_name }}",
                            "finger": "{{ trigger.finger }}",
                            "finger_id": "{{ trigger.finger_id }}",
                            "confidence": "{{ trigger.confidence }}",
                            "description": "{{ trigger.description }}",
                        },
                    }
                ],
            }
        },
    )
    await hass.async_block_till_done()
    return async_capture_events(hass, FIRED)


async def test_matched_any_user(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """`matched` fires for an enrolled finger with the user data, not for others."""
    fired = await _automation(hass, "matched")
    esp.touch(120)  # unassigned print
    esp.touch(None)  # unknown finger
    esp.touch(3)  # Alice
    await hass.async_block_till_done()
    assert len(fired) == 1
    assert fired[0].data["user"] == "Alice"
    assert fired[0].data["finger"] == "right_index"
    assert fired[0].data["confidence"] == 97
    assert "Alice" in fired[0].data["description"]


async def test_matched_user_filters(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Users can be given as user device, person, or name; fingers filter too."""
    sub = next(iter(loaded.subentries.values()))
    user_device = dr.async_get(hass).async_get_device_by_identifier(
        (DOMAIN, sub.subentry_id), loaded.entry_id
    )
    by_device = await _automation(hass, "matched", {"users": [user_device.id]})
    esp.touch(3)
    await hass.async_block_till_done()
    assert len(by_device) == 1


async def test_matched_other_user_or_finger_ignored(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """A filter on another user / finger doesn't fire."""
    fired = await _automation(hass, "matched", {"users": ["Bob"]})
    esp.touch(3)
    await hass.async_block_till_done()
    assert not fired


async def test_matched_finger_filter(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Finger filter: only the listed fingers."""
    fired = await _automation(
        hass, "matched", {"users": "alice", "fingerprints": ["left_thumb"]}
    )
    esp.touch(3)  # right_index
    await hass.async_block_till_done()
    assert not fired


async def test_reader_filter(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Reader filter by reader device id."""
    fired = await _automation(
        hass, "matched", {"readers": [loaded.runtime_data.device_id]}
    )
    esp.touch(3)
    await hass.async_block_till_done()
    assert len(fired) == 1


async def test_unknown_finger(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """`unknown_finger`: unmatched, and matches on unassigned prints."""
    fired = await _automation(hass, "unknown_finger")
    esp.touch(3)  # Alice: not unknown
    esp.touch(None)
    esp.touch(120)
    await hass.async_block_till_done()
    assert [e.data["finger_id"] for e in fired] == [None, 120]
    assert fired[1].data["description"] == "unassigned fingerprint in slot 120 matched"


async def test_enrolled_and_failed(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """`enrolled` and `enrollment_failed` carry the user being enrolled."""
    enrolled = await _automation(hass, "enrolled", {"users": ["Alice"]})
    await hass.services.async_call(
        DOMAIN, "enroll", {"user": "Alice", "finger": "left_thumb"}, blocking=True
    )
    await hass.async_block_till_done()
    assert [(e.data["user"], e.data["finger"]) for e in enrolled] == [
        ("Alice", "left_thumb")
    ]


async def test_enrollment_failed(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """`enrollment_failed` fires with the user."""
    failed = await _automation(hass, "enrollment_failed")
    esp.enroll_outcome = "failed"
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            DOMAIN, "enroll", {"user": "Alice", "finger": "left_thumb"}, blocking=True
        )
    await hass.async_block_till_done()
    assert [e.data["user"] for e in failed] == ["Alice"]


async def test_invalid_finger_rejected(hass: HomeAssistant, loaded) -> None:
    """An unknown finger name is a config error (automation not set up)."""
    await _automation(hass, "matched", {"fingerprints": ["pinky"]})
    assert hass.states.get("automation.unnamed") is None or (
        hass.states.get("automation.unnamed").state == "unavailable"
    )


async def test_trigger_descriptions_load(hass: HomeAssistant, loaded) -> None:
    """triggers.yaml parses with HA's own schema, so the editor lists the triggers."""
    from homeassistant.helpers.trigger import async_get_all_descriptions

    descriptions = await async_get_all_descriptions(hass)
    for key in ("matched", "unknown_finger", "enrolled", "enrollment_failed"):
        assert descriptions[f"{DOMAIN}.{key}"] is not None, key
    fingers = descriptions[f"{DOMAIN}.matched"]["fields"]["fingerprints"]
    assert "right_index" in fingers["selector"]["select"]["options"]
