"""Event entities for Fingerprinted."""

from __future__ import annotations

from typing import Any

from homeassistant.components.event import EventEntity
from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import FingerprintedConfigEntry
from .const import (
    EVENT_ENROLL_DONE,
    EVENT_ENROLL_FAILED,
    EVENT_ENROLL_SCAN,
    EVENT_MATCHED,
    EVENT_UNMATCHED,
)
from .entity import FingerprintedEntity
from .reader import FingerprintReader
from .user import UserEntity, async_setup_user_entities

# entity key → {logical event → entity event_type}
ENTITIES: dict[str, dict[str, str]] = {
    "scan": {EVENT_MATCHED: "matched", EVENT_UNMATCHED: "unmatched"},
    "enrollment": {
        EVENT_ENROLL_SCAN: "scan",
        EVENT_ENROLL_DONE: "done",
        EVENT_ENROLL_FAILED: "failed",
    },
}

# Events of a single user (on the user's device)
USER_EVENTS: dict[str, str] = {
    EVENT_MATCHED: "matched",
    EVENT_ENROLL_DONE: "enrolled",
    EVENT_ENROLL_FAILED: "enrollment_failed",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FingerprintedConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up event entities for mapped events only."""
    reader = entry.runtime_data
    async_add_entities(
        ReaderEvent(reader, key, {k: v for k, v in kinds.items() if k in reader.events})
        for key, kinds in ENTITIES.items()
        if any(k in reader.events for k in kinds)
    )
    user_kinds = {k: v for k, v in USER_EVENTS.items() if k in reader.events}
    if user_kinds:
        entry.async_on_unload(
            async_setup_user_entities(
                reader,
                async_add_entities,
                lambda r, sub: [UserFingerprintEvent(r, sub, user_kinds)],
            )
        )


class ReaderEvent(FingerprintedEntity, EventEntity):
    """Enriched fingerprint reader event."""

    def __init__(
        self, reader: FingerprintReader, key: str, kinds: dict[str, str]
    ) -> None:
        """Initialize the event entity."""
        super().__init__(reader, key)
        self._kinds = kinds
        self._attr_event_types = list(kinds.values())

    @callback
    def _handle_reader_event(self, kind: str, payload: dict[str, Any]) -> None:
        if (event_type := self._kinds.get(kind)) is None:
            return
        self._trigger_event(
            event_type, {k: v for k, v in payload.items() if k != "type"}
        )
        self.async_write_ha_state()


class UserFingerprintEvent(UserEntity, EventEntity):
    """A user's own fingerprint events: no need to filter on user in automations."""

    def __init__(
        self, reader: FingerprintReader, sub: ConfigSubentry, kinds: dict[str, str]
    ) -> None:
        """Initialize the event entity."""
        super().__init__(reader, sub, "user_fingerprint")
        self._kinds = kinds
        self._attr_event_types = list(kinds.values())

    @callback
    def _handle_user_event(self, kind: str, payload: dict[str, Any]) -> None:
        if (event_type := self._kinds.get(kind)) is None:
            return
        self._trigger_event(
            event_type,
            {k: payload.get(k) for k in ("finger", "finger_id", "confidence")},
        )
        self.async_write_ha_state()
