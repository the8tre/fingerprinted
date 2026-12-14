"""User subentry flow tests."""

from __future__ import annotations

from homeassistant.config_entries import SOURCE_RECONFIGURE, SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.fingerprinted.const import CONF_FINGERS, SUBENTRY_USER

from .conftest import FakeFingerprintReader


async def test_add_person_user(hass: HomeAssistant, loaded) -> None:
    """A person-backed user takes the person's name."""
    hass.states.async_set("person.bob", "home", {"friendly_name": "Bob"})
    result = await hass.config_entries.subentries.async_init(
        (loaded.entry_id, SUBENTRY_USER), context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"person_entity_id": "person.bob"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    sub = next(s for s in loaded.subentries.values() if s.title == "Bob")
    assert sub.data["person_entity_id"] == "person.bob"
    assert sub.unique_id == "person.bob"


async def test_duplicate_user(hass: HomeAssistant, loaded) -> None:
    """Same name twice is rejected."""
    result = await hass.config_entries.subentries.async_init(
        (loaded.entry_id, SUBENTRY_USER), context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"name": "alice"}
    )
    assert result["errors"] == {"base": "already_configured"}


async def test_enroll_from_ui(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Enroll runs as a progress step inside the subentry flow."""
    sub = next(iter(loaded.subentries.values()))
    result = await hass.config_entries.subentries.async_init(
        (loaded.entry_id, SUBENTRY_USER),
        context={"source": SOURCE_RECONFIGURE, "subentry_id": sub.subentry_id},
    )
    assert result["type"] is FlowResultType.MENU
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"next_step_id": "enroll_finger"}
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"finger": "left_thumb", "num_scans": 2}
    )
    assert result["type"] is FlowResultType.SHOW_PROGRESS
    await hass.async_block_till_done()
    result = await hass.config_entries.subentries.async_configure(result["flow_id"])
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "enrolled"
    slot = loaded.subentries[sub.subentry_id].data[CONF_FINGERS]["left_thumb"]
    assert slot in esp.slots


async def test_enroll_from_ui_failure(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """A failed enrollment ends the flow with the reader's error."""
    esp.enroll_outcome = "failed"
    sub = next(iter(loaded.subentries.values()))
    result = await hass.config_entries.subentries.async_init(
        (loaded.entry_id, SUBENTRY_USER),
        context={"source": SOURCE_RECONFIGURE, "subentry_id": sub.subentry_id},
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"next_step_id": "enroll_finger"}
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"finger": "left_thumb", "num_scans": 3}
    )
    await hass.async_block_till_done()
    result = await hass.config_entries.subentries.async_configure(result["flow_id"])
    assert result["reason"] == "enroll_failed"
    assert "left_thumb" not in loaded.subentries[sub.subentry_id].data[CONF_FINGERS]


async def test_remove_finger_from_ui(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Removing a finger in the UI deletes it on the reader."""
    sub = next(iter(loaded.subentries.values()))
    result = await hass.config_entries.subentries.async_init(
        (loaded.entry_id, SUBENTRY_USER),
        context={"source": SOURCE_RECONFIGURE, "subentry_id": sub.subentry_id},
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"next_step_id": "remove_finger"}
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"finger": "right_index"}
    )
    assert result["reason"] == "removed"
    await hass.async_block_till_done(wait_background_tasks=True)
    assert ("delete", {"finger_id": 3}) in esp.calls
    assert 3 not in esp.slots
