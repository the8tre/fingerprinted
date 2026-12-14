"""Diagnostics for Fingerprinted."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from homeassistant.components.diagnostics import async_redact_data
from homeassistant.core import HomeAssistant

from . import FingerprintedConfigEntry


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: FingerprintedConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a reader."""
    return async_redact_data(_diag(entry), TO_REDACT)


TO_REDACT = {"title", "name", "user_name", "person_entity_id"}


def _diag(entry: FingerprintedConfigEntry) -> dict[str, Any]:
    reader = entry.runtime_data
    return {
        "data": dict(entry.data),
        "options": dict(entry.options),
        "users": {
            sub.subentry_id: {"title": sub.title, **dict(sub.data)}
            for sub in reader.users()
        },
        "index": {slot: asdict(s) for slot, s in reader.index.items()},
        "last_scan": asdict(reader.last_scan),
    }
