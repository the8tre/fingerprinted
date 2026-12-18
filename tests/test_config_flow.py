"""Config and options flow tests."""

from __future__ import annotations

from unittest.mock import patch

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.fingerprinted.const import CONF_ACTIONS, CONF_EVENTS, DOMAIN

from .conftest import ACTIONS, EVENTS, PREFIX, FakeFingerprintReader


async def test_no_devices(hass: HomeAssistant) -> None:
    """Abort without ESPHome devices."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_devices"


async def test_full_flow_with_defaults(
    hass: HomeAssistant, esp: FakeFingerprintReader
) -> None:
    """Device pick → guessed actions (rgb → led_control) → default events."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["step_id"] == "user"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"device": esp.device_id}
    )
    assert result["step_id"] == "actions"
    defaults = {
        k.schema: k.default()
        for k in result["data_schema"].schema
        if k.schema in ACTIONS
    }
    assert defaults == ACTIONS

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**ACTIONS, "capacity": "200"}
    )
    assert result["step_id"] == "events"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**EVENTS, "listen": False}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"][CONF_ACTIONS] == ACTIONS
    assert result["options"][CONF_EVENTS] == EVENTS
    assert result["result"].unique_id == esp.device_id


async def test_actions_missing_params(
    hass: HomeAssistant, esp: FakeFingerprintReader
) -> None:
    """A service lacking required params is rejected."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"device": esp.device_id}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**ACTIONS, "enroll": "cancel_enroll", "capacity": "200"}
    )
    assert result["errors"] == {"enroll": "missing_params"}


async def test_listen_and_pick(hass: HomeAssistant, esp: FakeFingerprintReader) -> None:
    """Captured custom event names are proposed."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"device": esp.device_id}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**ACTIONS, "capacity": "200"}
    )
    with patch("custom_components.fingerprinted.const.LISTEN_SECONDS", 0.05):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {"listen": True}
        )
        assert result["type"] is FlowResultType.SHOW_PROGRESS
        custom = f"esphome.{PREFIX}_my_custom_match"
        hass.bus.async_fire(
            custom, {"device_id": esp.device_id, "finger_id": "1", "confidence": "50"}
        )
        esp.touch(None)  # real unmatched payload, guessed as `unmatched`
        hass.bus.async_fire("esphome.other_device_x", {"device_id": "other"})
        await hass.async_block_till_done(wait_background_tasks=True)

    result = await hass.config_entries.flow.async_configure(result["flow_id"])
    assert result["step_id"] == "pick_events"
    defaults = {k.schema: k.default() for k in result["data_schema"].schema}
    assert defaults["matched"] == custom
    assert defaults["unmatched"] == EVENTS["unmatched"]
    assert "other_device" not in result["description_placeholders"]["captured"]

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**{k: "-" for k in EVENTS}, "matched": custom}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["options"][CONF_EVENTS]["matched"] == custom
    assert result["options"][CONF_EVENTS]["unmatched"] == ""


async def test_options_flow_remaps_and_reloads(hass: HomeAssistant, loaded) -> None:
    """Options flow edits the mapping and reloads the entry."""
    result = await hass.config_entries.options.async_init(loaded.entry_id)
    assert result["type"] is FlowResultType.MENU
    assert result["menu_options"] == ["events", "listen", "actions"]
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "actions"}
    )
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**ACTIONS, "led_control": "-", "capacity": "1000"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY  # saved, no events page
    await hass.async_block_till_done()
    assert loaded.options[CONF_ACTIONS]["led_control"] is None
    assert loaded.options[CONF_EVENTS] == EVENTS
    assert loaded.runtime_data.capacity == 1000


async def test_options_flow_edits_events_only(hass: HomeAssistant, loaded) -> None:
    """Events can be edited directly; the menu shows the current names."""
    result = await hass.config_entries.options.async_init(loaded.entry_id)
    shown = result["description_placeholders"]["events"]
    assert f"- Fingerprint matched: `{EVENTS['matched']}`" in shown
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "events"}
    )
    assert result["step_id"] == "events"
    renamed = {**EVENTS, "matched": "esphome.custom_match"}
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**renamed, "listen": False}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert loaded.options[CONF_EVENTS]["matched"] == "esphome.custom_match"
    assert loaded.options[CONF_ACTIONS] == ACTIONS


async def test_options_flow_listen_from_menu(
    hass: HomeAssistant, esp: FakeFingerprintReader, loaded
) -> None:
    """Listen is one click from the menu and saves the picked events."""
    result = await hass.config_entries.options.async_init(loaded.entry_id)
    with patch("custom_components.fingerprinted.const.LISTEN_SECONDS", 0.05):
        result = await hass.config_entries.options.async_configure(
            result["flow_id"], {"next_step_id": "listen"}
        )
        assert result["type"] is FlowResultType.SHOW_PROGRESS
        esp.touch(3)
        await hass.async_block_till_done(wait_background_tasks=True)
    result = await hass.config_entries.options.async_configure(result["flow_id"])
    assert result["step_id"] == "pick_events"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {**{k: "-" for k in EVENTS}, "matched": EVENTS["matched"]}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert loaded.options[CONF_EVENTS]["matched"] == EVENTS["matched"]
    assert loaded.options[CONF_EVENTS]["unmatched"] == ""
