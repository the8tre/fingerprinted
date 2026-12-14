"""Sensors for Fingerprinted."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import FingerprintedConfigEntry
from .const import EVENT_MATCHED, FINGERS
from .entity import FingerprintedEntity
from .reader import FingerprintReader


async def async_setup_entry(
    hass: HomeAssistant,
    entry: FingerprintedConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up sensors."""
    reader = entry.runtime_data
    entities: list[SensorEntity] = [EnrolledCountSensor(reader)]
    if EVENT_MATCHED in reader.events:
        entities += [LastUserSensor(reader), LastFingerSensor(reader)]
    async_add_entities(entities)


class EnrolledCountSensor(FingerprintedEntity, SensorEntity):
    """Number of slots mapped to a user finger."""

    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, reader: FingerprintReader) -> None:
        """Initialize."""
        super().__init__(reader, "enrolled")

    @property
    def native_value(self) -> int:
        """Mapped slot count."""
        return len(self.reader.index)

    @callback
    def _handle_reader_event(self, kind: str, payload: dict[str, Any]) -> None:
        if kind == "mapping":
            self.async_write_ha_state()


class _LastScanSensor(FingerprintedEntity, SensorEntity):
    @callback
    def _handle_reader_event(self, kind: str, payload: dict[str, Any]) -> None:
        if kind in (EVENT_MATCHED, "mapping"):
            self.async_write_ha_state()


class LastUserSensor(_LastScanSensor):
    """User of the last matched finger."""

    def __init__(self, reader: FingerprintReader) -> None:
        """Initialize."""
        super().__init__(reader, "last_user")

    @property
    def native_value(self) -> str | None:
        """Last matched user name."""
        return self.reader.last_scan.user_name

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Slot and confidence of the last match."""
        last = self.reader.last_scan
        return {"finger_id": last.finger_id, "confidence": last.confidence}


class LastFingerSensor(_LastScanSensor):
    """Finger of the last match."""

    _attr_device_class = SensorDeviceClass.ENUM

    def __init__(self, reader: FingerprintReader) -> None:
        """Initialize."""
        super().__init__(reader, "last_finger")
        self._attr_options = list(FINGERS)

    @property
    def native_value(self) -> str | None:
        """Last matched finger."""
        return self.reader.last_scan.finger
