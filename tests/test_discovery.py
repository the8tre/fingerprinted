"""ESP device discovery: listing, ranking, filtering, guesses."""

from __future__ import annotations

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fingerprinted.const import DOMAIN
from custom_components.fingerprinted.discovery import (
    async_candidates,
    default_events,
    guess_actions,
    guess_event_kind,
    node_services,
)

from .fake_esp import SERVICES, FakeFingerprintReader

PLAIN = {"toggle_relay": {"description": "relay", "fields": {}}}
PARTIAL = {k: v for k, v in SERVICES.items() if k in ("enroll", "delete")}


def _node(hass: HomeAssistant, name: str, mac: str, **kw) -> FakeFingerprintReader:
    return FakeFingerprintReader(
        hass, device_name=name, title=name, mac=mac, **kw
    ).install()


async def _init_flow(hass: HomeAssistant):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )


def _listed(result) -> list[str]:
    selector = result["data_schema"].schema["device"]
    return [o["value"] for o in selector.config["options"]]


async def test_real_node_is_discovered(hass: HomeAssistant, esp) -> None:
    """The captured node is found with its 5 actions, all guessable."""
    [cand] = async_candidates(hass)
    assert cand.device_id == esp.device_id
    assert cand.device_name == "esphome-web-a20d7c"
    assert cand.title == "d1-mini-finger"
    assert cand.services == sorted(SERVICES)
    assert cand.score == 5


async def test_ranking_reader_first(hass: HomeAssistant) -> None:
    """Full reader, partial reader, plain ESP: listed in that order."""
    plain = _node(hass, "aaa-plain", "00:00:00:00:00:0a", services=PLAIN)
    partial = _node(hass, "bbb-partial", "00:00:00:00:00:0b", services=PARTIAL)
    full = _node(hass, "zzz-reader", "00:00:00:00:00:0c")

    cands = async_candidates(hass)
    assert [c.device_id for c in cands] == [
        full.device_id,
        partial.device_id,
        plain.device_id,
    ]
    assert [c.score for c in cands] == [5, 2, 0]

    result = await _init_flow(hass)
    assert _listed(result) == [full.device_id, partial.device_id, plain.device_id]
    assert result["data_schema"].schema["device"].config["options"][0]["label"] == (
        "zzz-reader (5/5 reader actions)"
    )


async def test_configured_reader_not_listed(hass: HomeAssistant, esp) -> None:
    """A configured ESP is shown with ✓ at the bottom; unconfigured listed first."""
    other = _node(hass, "second-reader", "00:00:00:00:00:0d")
    MockConfigEntry(domain=DOMAIN, unique_id=esp.device_id).add_to_hass(hass)

    result = await _init_flow(hass)
    # Available devices first, then configured ones.
    assert _listed(result) == [other.device_id, esp.device_id]
    # The configured one carries a ✓ marker.
    selector = result["data_schema"].schema["device"]
    configured_opt = next(
        o for o in selector.config["options"] if o["value"] == esp.device_id
    )
    assert " ✓" in configured_opt["label"]
    # Default is set to the first available (unconfigured) device.
    assert (
        result["data_schema"].schema["device"].config["options"][0]["value"]
        == other.device_id
    )


async def test_all_configured_aborts(hass: HomeAssistant, esp) -> None:
    """Abort when every ESP is already a reader."""
    MockConfigEntry(domain=DOMAIN, unique_id=esp.device_id).add_to_hass(hass)
    result = await _init_flow(hass)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_devices"


async def test_offline_node_listed_without_actions(hass: HomeAssistant) -> None:
    """Offline ESP (no actions registered yet) is listed with score 0."""
    node = _node(hass, "esphome-web-a20d7c", "00:00:00:00:00:0e", online=False)
    [cand] = async_candidates(hass)
    assert (cand.device_id, cand.services, cand.score) == (node.device_id, [], 0)

    node.connect()
    assert async_candidates(hass)[0].score == 5


async def test_entry_without_device_name_or_device_skipped(hass: HomeAssistant) -> None:
    """Old entries lacking device_name, or with no device, are ignored."""
    MockConfigEntry(domain="esphome", data={"host": "1.2.3.4"}).add_to_hass(hass)
    MockConfigEntry(
        domain="esphome", data={"host": "1.2.3.5", "device_name": "ghost"}
    ).add_to_hass(hass)
    assert async_candidates(hass) == []


async def test_nested_prefixes_do_not_leak(hass: HomeAssistant) -> None:
    """`esp` must not pick up `esp-kitchen`'s actions."""
    _node(hass, "esp", "00:00:00:00:00:10", services=PLAIN)
    _node(hass, "esp-kitchen", "00:00:00:00:00:11")
    assert node_services(hass, "esp") == ["toggle_relay"]
    assert node_services(hass, "esp-kitchen") == sorted(SERVICES)


async def test_pick_device_seeds_mapping(hass: HomeAssistant) -> None:
    """Picking a partial node prefills only what it has; events use its name."""
    node = _node(hass, "hall-finger", "00:00:00:00:00:12", services=PARTIAL)
    result = await _init_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"device": node.device_id}
    )
    defaults = {k.schema: k.default() for k in result["data_schema"].schema}
    assert defaults["enroll"] == "enroll"
    assert defaults["delete"] == "delete"
    assert defaults["led_control"] == "-"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {**defaults}
    )
    assert result["step_id"] == "events"
    suggested = {
        k.schema: (k.description or {}).get("suggested_value")
        for k in result["data_schema"].schema
    }
    assert suggested["matched"] == "esphome.hall_finger_finger_scan_matched"


def test_guess_actions_aliases() -> None:
    """Common alternative service names map to logical actions."""
    guess = guess_actions(["aura_led", "enroll_finger", "fingerprint_delete", "x"])
    assert guess == {
        "enroll": "enroll_finger",
        "cancel_enroll": None,
        "delete": "fingerprint_delete",
        "delete_all": None,
        "led_control": "aura_led",
    }


def test_guess_event_kind() -> None:
    """Event names from varied YAMLs are classified."""
    assert guess_event_kind("esphome.x_finger_scan_matched") == "matched"
    assert guess_event_kind("esphome.x_finger_scan_unmatched") == "unmatched"
    assert guess_event_kind("esphome.x_enrollment_scan") == "enrollment_scan"
    assert guess_event_kind("esphome.x_enroll_complete") == "enrollment_done"
    assert guess_event_kind("esphome.x_enrollment_failed") == "enrollment_failed"
    assert guess_event_kind("esphome.x_doorbell") is None


def test_default_events_from_device_name() -> None:
    """Hyphens become underscores, as ESPHome does."""
    assert default_events("esphome-web-a20d7c")["enrollment_done"] == (
        "esphome.esphome_web_a20d7c_enrollment_done"
    )
