"""Base entity for Fingerprinted."""

from __future__ import annotations

from typing import Any

from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DOMAIN
from .reader import FingerprintReader


class FingerprintedEntity(Entity):
    """Entity attached to a fingerprint reader device."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, reader: FingerprintReader, key: str) -> None:
        """Initialize the entity."""
        self.reader = reader
        self._attr_translation_key = key
        self._attr_unique_id = f"{reader.entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, reader.entry.entry_id)}
        )

    async def async_added_to_hass(self) -> None:
        """Subscribe to reader events."""
        self.async_on_remove(self.reader.add_listener(self._handle_reader_event))

    def _handle_reader_event(self, kind: str, payload: dict[str, Any]) -> None:
        """Handle an enriched reader event."""
        raise NotImplementedError
