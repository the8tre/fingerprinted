"""Sensors for Fingerprinted."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigSubentry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.util import dt as dt_util

from . import FingerprintedConfigEntry
from .const import EVENT_MATCHED, FINGERS
from .entity import FingerprintedEntity
from .reader import FingerprintReader
from .user import (
    FingerEntity,
    UserEntity,
    async_setup_finger_entities,
    async_setup_user_entities,
)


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
    entry.async_on_unload(
        async_setup_user_entities(reader, async_add_entities, _user_sensors)
    )
    entry.async_on_unload(
        async_setup_finger_entities(reader, async_add_entities, _finger_sensors)
    )


def _finger_sensors(
    reader: FingerprintReader, sub: ConfigSubentry, finger: str
) -> list[SensorEntity]:
    entities: list[SensorEntity] = [FingerSlotSensor(reader, sub, finger)]
    if EVENT_MATCHED in reader.events:
        entities.append(FingerLastMatchSensor(reader, sub, finger))
    return entities


def _user_sensors(reader: FingerprintReader, sub: ConfigSubentry) -> list[SensorEntity]:
    entities: list[SensorEntity] = [
        UserEnrolledSensor(reader, sub),
        UserFingersSensor(reader, sub),
    ]
    if EVENT_MATCHED in reader.events:
        entities.append(UserLastScanSensor(reader, sub))
    return entities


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


class UserEnrolledSensor(UserEntity, SensorEntity):
    """Number of enrolled fingers of a user; attributes map finger → slot."""

    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, reader: FingerprintReader, sub: ConfigSubentry) -> None:
        """Initialize."""
        super().__init__(reader, sub, "user_enrolled")

    @property
    def native_value(self) -> int:
        """Enrolled finger count."""
        return len(self.fingers)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Finger → slot."""
        return self.fingers


class UserFingersSensor(UserEntity, SensorEntity):
    """Readable list of a user's enrolled fingers."""

    def __init__(self, reader: FingerprintReader, sub: ConfigSubentry) -> None:
        """Initialize."""
        super().__init__(reader, sub, "user_fingers")

    @property
    def native_value(self) -> str:
        """E.g. "Right index, Left thumb", in hand order."""
        fingers = self.fingers
        names = [f.replace("_", " ").capitalize() for f in FINGERS if f in fingers]
        return ", ".join(names) or "None"


class UserLastScanSensor(UserEntity, SensorEntity, RestoreEntity):
    """When the user's finger last matched."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(self, reader: FingerprintReader, sub: ConfigSubentry) -> None:
        """Initialize."""
        super().__init__(reader, sub, "user_last_scan")
        self._attr_native_value: datetime | None = None
        self._attr_extra_state_attributes = {}

    async def async_added_to_hass(self) -> None:
        """Restore the last scan across restarts."""
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) is not None:
            self._attr_native_value = dt_util.parse_datetime(last.state)
            self._attr_extra_state_attributes = {
                k: last.attributes[k]
                for k in ("finger", "confidence")
                if k in last.attributes
            }

    @callback
    def _handle_user_event(self, kind: str, payload: dict[str, Any]) -> None:
        if kind == EVENT_MATCHED:
            self._attr_native_value = dt_util.utcnow()
            self._attr_extra_state_attributes = {
                "finger": payload.get("finger"),
                "confidence": payload.get("confidence"),
            }
            self.async_write_ha_state()


class FingerSlotSensor(FingerEntity, SensorEntity):
    """Slot (finger_id) holding this finger on the reader."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(
        self, reader: FingerprintReader, sub: ConfigSubentry, finger: str
    ) -> None:
        """Initialize."""
        super().__init__(reader, sub, finger, "finger_slot")

    @property
    def native_value(self) -> int | None:
        """Slot number."""
        return self.slot


class FingerLastMatchSensor(FingerEntity, SensorEntity, RestoreEntity):
    """When this finger last matched."""

    _attr_device_class = SensorDeviceClass.TIMESTAMP

    def __init__(
        self, reader: FingerprintReader, sub: ConfigSubentry, finger: str
    ) -> None:
        """Initialize."""
        super().__init__(reader, sub, finger, "finger_last_match")
        self._attr_native_value: datetime | None = None

    async def async_added_to_hass(self) -> None:
        """Restore across restarts."""
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) is not None:
            self._attr_native_value = dt_util.parse_datetime(last.state)

    @callback
    def _handle_user_event(self, kind: str, payload: dict[str, Any]) -> None:
        if kind == EVENT_MATCHED and payload.get("finger") == self.finger:
            self._attr_native_value = dt_util.utcnow()
            self._attr_extra_state_attributes = {
                "confidence": payload.get("confidence")
            }
            self.async_write_ha_state()
