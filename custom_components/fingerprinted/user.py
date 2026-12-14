"""Per-user devices: one device per user subentry, linked to the reader."""

from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

from homeassistant.config_entries import ConfigSubentry
from homeassistant.core import callback
from homeassistant.helpers.device_registry import ChildDeviceInfo, DeviceInfo
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import CONF_FINGERS, DOMAIN
from .reader import FingerprintReader, finger_identifier


class UserEntity(Entity):
    """Entity on a user's device."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(
        self, reader: FingerprintReader, subentry: ConfigSubentry, key: str
    ) -> None:
        """Initialize the entity."""
        self.reader = reader
        self.subentry_id = subentry.subentry_id
        self._attr_translation_key = key
        self._attr_unique_id = f"{subentry.subentry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, subentry.subentry_id)},
            name=subentry.title,
            manufacturer="Fingerprinted",
            model="Fingerprint user",
            via_device_id=reader.device_id,
        )

    @property
    def subentry(self) -> ConfigSubentry | None:
        """Current subentry (data changes on enroll/remove)."""
        return self.reader.entry.subentries.get(self.subentry_id)

    @property
    def fingers(self) -> dict[str, int]:
        """Finger → slot."""
        sub = self.subentry
        return dict(sub.data.get(CONF_FINGERS, {})) if sub else {}

    async def async_added_to_hass(self) -> None:
        """Subscribe to reader events."""
        self.async_on_remove(self.reader.add_listener(self._on_reader_event))

    @callback
    def _on_reader_event(self, kind: str, payload: dict[str, Any]) -> None:
        if kind == "mapping" or payload.get("user_id") == self.subentry_id:
            self._handle_user_event(kind, payload)

    @callback
    def _handle_user_event(self, kind: str, payload: dict[str, Any]) -> None:
        """Handle a mapping change or an event of this user."""
        self.async_write_ha_state()


@callback
def async_setup_user_entities(
    reader: FingerprintReader,
    async_add_entities: AddConfigEntryEntitiesCallback,
    build: Callable[[FingerprintReader, ConfigSubentry], Iterable[Entity]],
) -> Callable[[], None]:
    """Add a platform's entities for every user, now and when users are added."""
    added: set[str] = set()

    @callback
    def _sync(kind: str = "mapping", _payload: dict[str, Any] | None = None) -> None:
        if kind != "mapping":
            return
        current = {sub.subentry_id: sub for sub in reader.users()}
        added.intersection_update(current)  # forget removed users
        for subentry_id, sub in current.items():
            if subentry_id not in added:
                added.add(subentry_id)
                async_add_entities(build(reader, sub), config_subentry_id=subentry_id)

    _sync()
    return reader.add_listener(_sync)


class FingerEntity(UserEntity):
    """Entity on the child device of a user's finger."""

    def __init__(
        self, reader: FingerprintReader, subentry: ConfigSubentry, finger: str, key: str
    ) -> None:
        """Initialize the entity."""
        super().__init__(reader, subentry, key)
        self.finger = finger
        self._attr_unique_id = f"{subentry.subentry_id}_{finger}_{key}"
        self._attr_device_info = ChildDeviceInfo(
            identifiers={finger_identifier(subentry.subentry_id, finger)},
            parent_device_id=reader.user_device_id(subentry.subentry_id) or "",
            translation_key=finger,
        )

    @property
    def slot(self) -> int | None:
        """Slot of this finger on the reader."""
        return self.fingers.get(self.finger)


@callback
def async_setup_finger_entities(
    reader: FingerprintReader,
    async_add_entities: AddConfigEntryEntitiesCallback,
    build: Callable[[FingerprintReader, ConfigSubentry, str], Iterable[Entity]],
) -> Callable[[], None]:
    """Add a platform's entities for every enrolled finger, now and on enroll."""
    added: set[tuple[str, str]] = set()

    @callback
    def _sync(kind: str = "mapping", _payload: dict[str, Any] | None = None) -> None:
        if kind != "mapping":
            return
        current = {
            (sub.subentry_id, finger): sub
            for sub in reader.users()
            for finger in sub.data.get(CONF_FINGERS, {})
        }
        added.intersection_update(current)  # removed fingers lose their device
        for key, sub in current.items():
            if key not in added:
                added.add(key)
                async_add_entities(
                    build(reader, sub, key[1]), config_subentry_id=sub.subentry_id
                )

    _sync()
    return reader.add_listener(_sync)
