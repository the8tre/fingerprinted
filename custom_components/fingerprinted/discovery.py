"""Discovery of ESPHome fingerprint readers, their actions and events."""

from __future__ import annotations

from dataclasses import dataclass, field

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.service import async_get_cached_service_description

from .const import (
    ACTION_ALIASES,
    ACTION_KINDS,
    ACTION_OPTIONAL_PARAMS,
    ACTION_PARAMS,
    ESPHOME_DOMAIN,
    EVENT_DEFAULT_SUFFIX,
    EVENT_ENROLL_DONE,
    EVENT_ENROLL_FAILED,
    EVENT_ENROLL_SCAN,
    EVENT_MATCHED,
    EVENT_UNMATCHED,
)


@dataclass(slots=True)
class Candidate:
    """An ESPHome device that may host a fingerprint reader."""

    entry_id: str
    device_id: str
    device_name: str
    title: str
    services: list[str] = field(default_factory=list)

    @property
    def score(self) -> int:
        """Number of logical actions a service could be guessed for."""
        return sum(1 for v in guess_actions(self.services).values() if v)


def service_prefix(device_name: str) -> str:
    """Return the prefix ESPHome uses for a node's API services and events."""
    return f"{device_name.replace('-', '_')}_"


@callback
def node_services(hass: HomeAssistant, device_name: str) -> list[str]:
    """Return the API service suffixes registered by an ESPHome node.

    Prefixes can nest (`esp_` vs `esp_kitchen_`), so services belonging to a
    node with a longer matching prefix are left out.
    """
    prefix = service_prefix(device_name)
    longer = [
        p
        for entry in hass.config_entries.async_entries(ESPHOME_DOMAIN)
        if (name := entry.data.get("device_name"))
        and (p := service_prefix(name)) != prefix
        and p.startswith(prefix)
    ]
    return sorted(
        name.removeprefix(prefix)
        for name in hass.services.async_services_for_domain(ESPHOME_DOMAIN)
        if name.startswith(prefix) and not any(name.startswith(p) for p in longer)
    )


@callback
def async_candidates(hass: HomeAssistant) -> list[Candidate]:
    """List ESPHome devices, best fingerprint-reader match first."""
    dev_reg = dr.async_get(hass)
    result: list[Candidate] = []
    for entry in hass.config_entries.async_entries(ESPHOME_DOMAIN):
        device_name = entry.data.get("device_name")
        if not device_name:
            continue
        devices = dr.async_entries_for_config_entry(dev_reg, entry.entry_id)
        if not devices:
            continue
        device = devices[0]
        result.append(
            Candidate(
                entry_id=entry.entry_id,
                device_id=device.id,
                device_name=device_name,
                title=device.name_by_user or device.name or entry.title,
                services=node_services(hass, device_name),
            )
        )
    result.sort(key=lambda c: (-c.score, c.title))
    return result


def guess_actions(services: list[str]) -> dict[str, str | None]:
    """Guess which ESP service implements each logical action."""
    available = set(services)
    guess: dict[str, str | None] = {}
    for kind in ACTION_KINDS:
        guess[kind] = next((a for a in ACTION_ALIASES[kind] if a in available), None)
    return guess


def default_events(device_name: str) -> dict[str, str]:
    """Return conventional ESP event names for a node."""
    prefix = service_prefix(device_name)
    return {
        kind: f"esphome.{prefix}{suffix}"
        for kind, suffix in EVENT_DEFAULT_SUFFIX.items()
    }


def guess_event_kind(event_type: str) -> str | None:
    """Guess the logical event behind an ESP event name."""
    name = event_type.lower()
    if "unmatch" in name:
        return EVENT_UNMATCHED
    if "match" in name:
        return EVENT_MATCHED
    if "enroll" in name:
        if "fail" in name:
            return EVENT_ENROLL_FAILED
        if "done" in name or "complete" in name or "success" in name:
            return EVENT_ENROLL_DONE
        if "scan" in name:
            return EVENT_ENROLL_SCAN
    return None


@callback
def missing_params(
    hass: HomeAssistant, device_name: str, kind: str, service: str
) -> list[str]:
    """Return required parameters the ESP service does not declare."""
    description = async_get_cached_service_description(
        hass, ESPHOME_DOMAIN, f"{service_prefix(device_name)}{service}"
    )
    if description is None:
        return []  # Can't tell; don't block the user.
    fields = description.get("fields", {})
    optional = ACTION_OPTIONAL_PARAMS.get(kind, ())
    return [p for p in ACTION_PARAMS[kind] if p not in fields and p not in optional]


@callback
def detected_params(
    hass: HomeAssistant, device_name: str, kind: str, service: str
) -> list[str] | None:
    """Return the parameters the ESP service actually declares, or None if unknown."""
    description = async_get_cached_service_description(
        hass, ESPHOME_DOMAIN, f"{service_prefix(device_name)}{service}"
    )
    if description is None:
        return None
    fields = description.get("fields", {})
    return [p for p in ACTION_PARAMS[kind] if p in fields]
