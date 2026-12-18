"""User subentry flow tests."""

from __future__ import annotations

from homeassistant.config_entries import SOURCE_RECONFIGURE, SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType, InvalidData
import pytest

from custom_components.fingerprinted.const import (
    CONF_ACTION_PARAMS,
    CONF_FINGERS,
    FINGERS,
    SUBENTRY_USER,
)

from .conftest import FakeFingerprintReader


async def test_add_person_user(hass: HomeAssistant, loaded) -> None:
    """A person-backed user takes the person's name."""
    hass.states.async_set("person.bob", "home", {"friendly_name": "Bob"})
    result = await hass.config_entries.subentries.async_init(
        (loaded.entry_id, SUBENTRY_USER), context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"next_step_id": "person"}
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
        result["flow_id"], {"next_step_id": "name"}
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


async def test_enroll_no_num_scans_field(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """When num_scans isn't detected, the field is hidden and not sent to ESP."""

    # Patch _svc_enroll to accept finger_id only (FPC2532-style).
    async def _fpc_enroll(finger_id: int) -> None:
        esp._enroll_slot = finger_id
        esp._enrollment = hass.async_create_task(
            esp._run_enrollment(finger_id, 1, esp.enroll_outcome)
        )

    esp._svc_enroll = _fpc_enroll
    hass.config_entries.async_update_entry(
        loaded,
        options={**loaded.options, CONF_ACTION_PARAMS: {"enroll": ["finger_id"]}},
    )
    await hass.async_block_till_done()
    sub = next(iter(loaded.subentries.values()))
    result = await hass.config_entries.subentries.async_init(
        (loaded.entry_id, SUBENTRY_USER),
        context={"source": SOURCE_RECONFIGURE, "subentry_id": sub.subentry_id},
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"next_step_id": "enroll_finger"}
    )
    assert result["type"] is FlowResultType.FORM
    assert "num_scans" not in result["data_schema"].schema
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"finger": "left_thumb"}
    )
    assert result["type"] is FlowResultType.SHOW_PROGRESS
    await hass.async_block_till_done()
    result = await hass.config_entries.subentries.async_configure(result["flow_id"])
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "enrolled"
    # num_scans must not have been sent to the ESP
    enroll_calls = [c for c in esp.calls if c[0] == "enroll"]
    assert all("num_scans" not in c[1] for c in enroll_calls)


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


async def test_manage_dialogs_show_user_and_finger_names(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Every manage step knows the user; fingers use their translated names."""
    sub = next(iter(loaded.subentries.values()))
    result = await hass.config_entries.subentries.async_init(
        (loaded.entry_id, SUBENTRY_USER),
        context={"source": SOURCE_RECONFIGURE, "subentry_id": sub.subentry_id},
    )
    assert result["description_placeholders"] == {
        "user": "Alice",
        "fingers": "Right index (#3)",
    }
    for step in ("enroll_finger", "assign_slot", "remove_finger", "rename"):
        menu = await hass.config_entries.subentries.async_init(
            (loaded.entry_id, SUBENTRY_USER),
            context={"source": SOURCE_RECONFIGURE, "subentry_id": sub.subentry_id},
        )
        form = await hass.config_entries.subentries.async_configure(
            menu["flow_id"], {"next_step_id": step}
        )
        assert form["description_placeholders"]["user"] == "Alice", step
        hass.config_entries.subentries.async_abort(form["flow_id"])

    result = await hass.config_entries.subentries.async_init(
        (loaded.entry_id, SUBENTRY_USER),
        context={"source": SOURCE_RECONFIGURE, "subentry_id": sub.subentry_id},
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"next_step_id": "enroll_finger"}
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"finger": "left_thumb", "num_scans": 2}
    )
    assert result["description_placeholders"]["finger"] == "Left thumb"
    await hass.async_block_till_done()
    result = await hass.config_entries.subentries.async_configure(result["flow_id"])
    assert result["reason"] == "enrolled"
    assert result["description_placeholders"]["user"] == "Alice"
    assert result["description_placeholders"]["finger"] == "Left thumb"


async def _open(hass: HomeAssistant, entry, sub, step: str):
    menu = await hass.config_entries.subentries.async_init(
        (entry.entry_id, SUBENTRY_USER),
        context={"source": SOURCE_RECONFIGURE, "subentry_id": sub.subentry_id},
    )
    return await hass.config_entries.subentries.async_configure(
        menu["flow_id"], {"next_step_id": step}
    )


def _finger_labels(result) -> dict[str, str]:
    field = next(k for k in result["data_schema"].schema if k.schema == "finger")
    options = result["data_schema"].schema[field].config["options"]
    return {o["value"]: o["label"] for o in options}


async def test_enrolled_fingers_marked(hass: HomeAssistant, loaded) -> None:
    """All fingers are listed, enrolled ones marked; assign refuses them."""
    sub = next(iter(loaded.subentries.values()))  # Alice: right_index in slot 3
    for step, data in (("assign_slot", {"finger": "right_index", "slot": 120}),):
        result = await _open(hass, loaded, sub, step)
        labels = _finger_labels(result)
        assert len(labels) == 10, step
        assert labels["right_index"] == "Right index ✓ #3", step
        assert labels["left_thumb"] == "Left thumb", step
        result = await hass.config_entries.subentries.async_configure(
            result["flow_id"], data
        )
        assert result["errors"] == {"finger": "finger_enrolled"}, step
        hass.config_entries.subentries.async_abort(result["flow_id"])
    result = await _open(hass, loaded, sub, "enroll_finger")
    assert _finger_labels(result)["right_index"] == "Right index ✓ #3"


async def test_replace_enrolled_finger(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Picking an enrolled finger asks first, then re-enrolls in its own slot."""
    sub = next(iter(loaded.subentries.values()))
    result = await _open(hass, loaded, sub, "enroll_finger")
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"finger": "right_index", "num_scans": 2}
    )
    assert result["step_id"] == "confirm_replace"
    assert result["description_placeholders"]["slot"] == "3"
    assert result["description_placeholders"]["finger"] == "Right index"
    result = await hass.config_entries.subentries.async_configure(result["flow_id"], {})
    assert result["type"] is FlowResultType.SHOW_PROGRESS
    await hass.async_block_till_done()
    result = await hass.config_entries.subentries.async_configure(result["flow_id"])
    assert result["reason"] == "enrolled"
    assert loaded.subentries[sub.subentry_id].data[CONF_FINGERS] == {"right_index": 3}
    assert ("enroll", {"finger_id": 3, "num_scans": 2}) in esp.calls


async def test_all_fingers_enrolled(hass: HomeAssistant, loaded) -> None:
    """With every finger enrolled, enroll and assign explain instead of a form."""
    sub = next(iter(loaded.subentries.values()))
    hass.config_entries.async_update_subentry(
        loaded,
        sub,
        data={**sub.data, CONF_FINGERS: {f: 10 + i for i, f in enumerate(FINGERS)}},
    )
    await hass.async_block_till_done()
    for step in ("enroll_finger", "assign_slot"):
        result = await _open(hass, loaded, loaded.subentries[sub.subentry_id], step)
        assert result["type"] is FlowResultType.ABORT, step
        assert result["reason"] == "all_fingers_enrolled"


async def test_rename_only_for_plain_names(hass: HomeAssistant, loaded) -> None:
    """Plain-name users can be renamed; person-linked users can't."""
    alice = next(iter(loaded.subentries.values()))
    result = await hass.config_entries.subentries.async_init(
        (loaded.entry_id, SUBENTRY_USER),
        context={"source": SOURCE_RECONFIGURE, "subentry_id": alice.subentry_id},
    )
    assert "rename" in result["menu_options"]
    hass.config_entries.subentries.async_abort(result["flow_id"])

    hass.states.async_set("person.bob", "home", {"friendly_name": "Bob"})
    result = await hass.config_entries.subentries.async_init(
        (loaded.entry_id, SUBENTRY_USER), context={"source": SOURCE_USER}
    )
    result = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"next_step_id": "person"}
    )
    await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"person_entity_id": "person.bob"}
    )
    bob = next(s for s in loaded.subentries.values() if s.title == "Bob")
    result = await hass.config_entries.subentries.async_init(
        (loaded.entry_id, SUBENTRY_USER),
        context={"source": SOURCE_RECONFIGURE, "subentry_id": bob.subentry_id},
    )
    assert "rename" not in result["menu_options"]
    with pytest.raises(InvalidData):  # not reachable either
        await hass.config_entries.subentries.async_configure(
            result["flow_id"], {"next_step_id": "rename"}
        )


async def test_add_user_menu(hass: HomeAssistant, loaded) -> None:
    """Add user asks person-or-name first; each step has only its own field."""
    hass.states.async_set("person.bob", "home", {"friendly_name": "Bob"})
    result = await hass.config_entries.subentries.async_init(
        (loaded.entry_id, SUBENTRY_USER), context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.MENU
    assert result["menu_options"] == ["person", "name"]
    person = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"next_step_id": "person"}
    )
    assert [k.schema for k in person["data_schema"].schema] == ["person_entity_id"]
    result = await hass.config_entries.subentries.async_configure(
        person["flow_id"], {"person_entity_id": "person.bob"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY

    # Linked persons are no longer offered.
    result = await hass.config_entries.subentries.async_init(
        (loaded.entry_id, SUBENTRY_USER), context={"source": SOURCE_USER}
    )
    person = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"next_step_id": "person"}
    )
    field = next(iter(person["data_schema"].schema))
    assert (
        "person.bob" in person["data_schema"].schema[field].config["exclude_entities"]
    )
    hass.config_entries.subentries.async_abort(person["flow_id"])

    result = await hass.config_entries.subentries.async_init(
        (loaded.entry_id, SUBENTRY_USER), context={"source": SOURCE_USER}
    )
    name = await hass.config_entries.subentries.async_configure(
        result["flow_id"], {"next_step_id": "name"}
    )
    assert [k.schema for k in name["data_schema"].schema] == ["name"]
    result = await hass.config_entries.subentries.async_configure(
        name["flow_id"], {"name": "  "}
    )
    assert result["errors"] == {"base": "name_required"}
