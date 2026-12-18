"""Runtime model of a fingerprint reader."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from homeassistant.config_entries import ConfigEntry, ConfigSubentry
from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import device_registry as dr, issue_registry as ir

from .const import (
    ACTION_CANCEL_ENROLL,
    ACTION_DELETE,
    ACTION_DELETE_ALL,
    ACTION_ENROLL,
    ACTION_LED_CONTROL,
    CONF_ACTION_PARAMS,
    CONF_ACTIONS,
    CONF_CAPACITY,
    CONF_DEVICE_NAME,
    CONF_ESPHOME_DEVICE_ID,
    CONF_EVENTS,
    CONF_FINGERS,
    CONF_PERSON,
    CONF_USER_NAME,
    DEFAULT_CAPACITY,
    DOMAIN,
    ENROLL_TIMEOUT,
    ESPHOME_DOMAIN,
    EVENT_ENROLL_DONE,
    EVENT_ENROLL_FAILED,
    EVENT_ENROLL_SCAN,
    EVENT_MATCHED,
    EVENT_UNMATCHED,
    FINGERPRINTED_EVENT,
    LOGGER,
    SUBENTRY_USER,
)
from .discovery import service_prefix

type ReaderListener = Callable[[str, dict[str, Any]], None]


class EnrollmentFailed(HomeAssistantError):
    """The reader reported a failed enrollment."""


@dataclass(slots=True)
class Slot:
    """A slot on the reader mapped to a user's finger."""

    subentry_id: str
    finger: str


@dataclass(slots=True)
class PendingEnrollment:
    """An enrollment waiting for the reader."""

    slot: int
    num_scans: int
    future: asyncio.Future[int]
    subentry_id: str = ""
    finger: str = ""
    on_scan: Callable[[int], None] | None = None
    scans: int = 0


@dataclass(slots=True)
class LastScan:
    """Last matched scan."""

    user_name: str | None = None
    finger: str | None = None
    finger_id: int | None = None
    confidence: int | None = None


@dataclass
class FingerprintReader:
    """Glue between the ESP events/actions and the user/finger mapping."""

    hass: HomeAssistant
    entry: ConfigEntry
    device_id: str | None = None
    options_snapshot: dict[str, Any] = field(default_factory=dict)
    last_scan: LastScan = field(default_factory=LastScan)
    _index: dict[int, Slot] = field(default_factory=dict)
    _pending: PendingEnrollment | None = None
    _listeners: list[ReaderListener] = field(default_factory=list)
    _enroll_lock: asyncio.Lock = field(default_factory=asyncio.Lock)

    # ---- configuration -------------------------------------------------

    @property
    def esphome_device_id(self) -> str:
        """ESPHome device the reader is attached to."""
        return self.entry.data[CONF_ESPHOME_DEVICE_ID]

    @property
    def events(self) -> dict[str, str]:
        """Logical event → ESP bus event name (unmapped ones omitted)."""
        return {k: v for k, v in self.entry.options.get(CONF_EVENTS, {}).items() if v}

    @property
    def actions(self) -> dict[str, str]:
        """Logical action → ESP service suffix (unmapped ones omitted)."""
        return {k: v for k, v in self.entry.options.get(CONF_ACTIONS, {}).items() if v}

    @property
    def action_params(self) -> dict[str, list[str] | None]:
        """Detected params per logical action (None = unknown / not stored yet)."""
        return dict(self.entry.options.get(CONF_ACTION_PARAMS, {}))

    @property
    def capacity(self) -> int:
        """Number of slots available on the reader."""
        return int(self.entry.options.get(CONF_CAPACITY, DEFAULT_CAPACITY))

    @property
    def index(self) -> dict[int, Slot]:
        """Slot → user finger."""
        return self._index

    def users(self) -> list[ConfigSubentry]:
        """User subentries."""
        return [
            s
            for s in self.entry.subentries.values()
            if s.subentry_type == SUBENTRY_USER
        ]

    # ---- lifecycle -----------------------------------------------------

    @callback
    def async_start(self) -> list[CALLBACK_TYPE]:
        """Subscribe to the mapped ESP events."""
        self._index = self._build_index()
        unsubs: list[CALLBACK_TYPE] = []
        for kind, event_type in self.events.items():
            unsubs.append(self.hass.bus.async_listen(event_type, self._listener(kind)))
        unsubs.append(
            self.hass.bus.async_listen(
                EVENT_STATE_CHANGED,
                self._on_person_changed,
                event_filter=self._is_linked_person,
            )
        )
        self.async_sync_person_names()
        return unsubs

    # ---- person-linked users follow the person's name -------------------

    def _persons(self) -> dict[str, ConfigSubentry]:
        return {
            person: sub for sub in self.users() if (person := sub.data.get(CONF_PERSON))
        }

    @callback
    def _is_linked_person(self, event_data: Any) -> bool:
        return event_data["entity_id"] in self._persons()

    @callback
    def _on_person_changed(self, event: Event) -> None:
        entity_id = event.data["entity_id"]
        if (state := event.data.get("new_state")) is not None:
            self._set_user_name(self._persons()[entity_id], state.name)
        else:
            self._on_person_deleted(entity_id)

    @callback
    def _on_person_deleted(self, entity_id: str) -> None:
        sub = self._persons().get(entity_id)
        if sub is None:
            return
        dev_reg = dr.async_get(self.hass)
        if (device_id := self.user_device_id(sub.subentry_id)) is not None:
            dev_reg.async_update_device(
                device_id, disabled_by=dr.DeviceEntryDisabler.INTEGRATION
            )

    @callback
    def async_sync_person_names(self) -> None:
        """Rename person-linked users whose person was renamed meanwhile."""
        for person, sub in self._persons().items():
            if (state := self.hass.states.get(person)) is not None:
                self._set_user_name(sub, state.name)

    @callback
    def _set_user_name(self, sub: ConfigSubentry, name: str) -> None:
        if not name or (sub.title == name and sub.data.get(CONF_USER_NAME) == name):
            return
        LOGGER.debug("User %s follows person rename to %s", sub.title, name)
        self.hass.config_entries.async_update_subentry(
            self.entry, sub, title=name, data={**sub.data, CONF_USER_NAME: name}
        )

    def _listener(self, kind: str) -> Callable[[Event], None]:
        @callback
        def _on_event(event: Event) -> None:
            self._handle_event(kind, event)

        return _on_event

    @callback
    def async_stop(self) -> None:
        """Abort any pending enrollment."""
        if self._pending and not self._pending.future.done():
            self._pending.future.cancel()

    @callback
    def add_listener(self, listener: ReaderListener) -> CALLBACK_TYPE:
        """Listen to enriched reader events (kind, payload)."""
        self._listeners.append(listener)
        return lambda: self._listeners.remove(listener)

    def _build_index(self) -> dict[int, Slot]:
        index: dict[int, Slot] = {}
        for sub in self.users():
            for finger, slot in sub.data.get(CONF_FINGERS, {}).items():
                index[int(slot)] = Slot(sub.subentry_id, finger)
        return index

    @callback
    def async_subentries_changed(self) -> None:
        """Rebuild index; delete slots removed from the mapping on the reader."""
        new = self._build_index()
        removed = set(self._index) - set(new)
        self._index = new
        for slot in removed:
            ir.async_delete_issue(self.hass, DOMAIN, self._issue_id(slot))
            if ACTION_DELETE in self.actions:
                self.entry.async_create_background_task(
                    self.hass, self._async_safe_delete(slot), f"{DOMAIN} delete {slot}"
                )
        for slot in new:
            ir.async_delete_issue(self.hass, DOMAIN, self._issue_id(slot))
        self.async_sync_devices()
        self._notify("mapping", {})

    @callback
    def async_sync_devices(self) -> None:
        """One device per user, with a child device per enrolled finger."""
        dev_reg = dr.async_get(self.hass)
        entry_id = self.entry.entry_id
        for sub in self.users():
            user_device = dev_reg.async_get_or_create(
                config_entry_id=entry_id,
                config_subentry_id=sub.subentry_id,
                identifiers={(DOMAIN, sub.subentry_id)},
                name=sub.title,
                manufacturer="Fingerprinted",
                model="Fingerprint user",
                via_device_id=self.device_id,
            )
            fingers = sub.data.get(CONF_FINGERS, {})
            wanted = {finger_identifier(sub.subentry_id, f) for f in fingers}
            for child in dr.async_entries_for_parent_device(dev_reg, user_device.id):
                if not child.identifiers & wanted:
                    dev_reg.async_remove_device(child.id)
            for finger in fingers:
                dev_reg.async_get_or_create_child(
                    config_entry_id=entry_id,
                    config_subentry_id=sub.subentry_id,
                    identifiers={finger_identifier(sub.subentry_id, finger)},
                    parent_device_id=user_device.id,
                    translation_key=finger,
                )

    def user_device_id(self, subentry_id: str) -> str | None:
        """Device id of a user."""
        device = dr.async_get(self.hass).async_get_device_by_identifier(
            (DOMAIN, subentry_id), self.entry.entry_id
        )
        return device.id if device else None

    async def _async_safe_delete(self, slot: int) -> None:
        try:
            await self._async_call(ACTION_DELETE, finger_id=slot)
        except HomeAssistantError as err:
            LOGGER.warning("Could not delete slot %s on reader: %s", slot, err)

    # ---- events --------------------------------------------------------

    @callback
    def _handle_event(self, kind: str, event: Event) -> None:
        data = event.data
        if (dev := data.get("device_id")) is not None and dev != self.esphome_device_id:
            return
        try:
            finger_id = _int(data.get("finger_id"))
            confidence = _int(data.get("confidence"))
            scan_num = _int(data.get("scan_num"))
        except ValueError:
            LOGGER.warning("Ignoring %s with invalid data: %s", event.event_type, data)
            return

        payload = self.describe_slot(finger_id)
        pending = self._pending
        if (
            kind in (EVENT_ENROLL_SCAN, EVENT_ENROLL_DONE, EVENT_ENROLL_FAILED)
            and pending is not None
            and finger_id == pending.slot
        ):
            # Not mapped yet: describe the user/finger being enrolled.
            payload = self.describe_slot(None) | self._describe(
                pending.subentry_id, pending.finger
            )
        payload |= {
            "type": kind,
            "reader_device_id": self.device_id,
            "esphome_device_id": self.esphome_device_id,
            "finger_id": finger_id,
        }
        if kind == EVENT_MATCHED:
            payload["confidence"] = confidence
            self.last_scan = LastScan(
                payload["user_name"], payload["finger"], finger_id, confidence
            )
            if finger_id is not None and finger_id not in self._index:
                self._raise_unknown_slot(finger_id)
        elif kind == EVENT_UNMATCHED:
            payload["finger_id"] = None
        elif kind == EVENT_ENROLL_SCAN:
            payload["scan_num"] = scan_num
        self._resolve_enrollment(kind, finger_id, scan_num)

        self.hass.bus.async_fire(FINGERPRINTED_EVENT, payload)
        self._notify(kind, payload)

    @callback
    def _notify(self, kind: str, payload: dict[str, Any]) -> None:
        for listener in list(self._listeners):
            listener(kind, payload)

    def describe_slot(self, finger_id: int | None) -> dict[str, Any]:
        """User/finger info for a slot."""
        info: dict[str, Any] = {
            "user_id": None,
            "user_name": None,
            "person_entity_id": None,
            "finger": None,
        }
        if finger_id is None or (slot := self._index.get(finger_id)) is None:
            return info
        return info | self._describe(slot.subentry_id, slot.finger)

    def _describe(self, subentry_id: str, finger: str) -> dict[str, Any]:
        sub = self.entry.subentries.get(subentry_id)
        if sub is None:
            return {}
        return {
            "user_id": sub.subentry_id,
            "user_name": sub.data.get(CONF_USER_NAME, sub.title),
            "person_entity_id": sub.data.get(CONF_PERSON),
            "finger": finger,
        }

    def _issue_id(self, slot: int) -> str:
        return f"unknown_slot_{self.entry.entry_id}_{slot}"

    @callback
    def _raise_unknown_slot(self, slot: int) -> None:
        ir.async_create_issue(
            self.hass,
            DOMAIN,
            self._issue_id(slot),
            is_fixable=False,
            severity=ir.IssueSeverity.WARNING,
            translation_key="unknown_slot",
            translation_placeholders={"slot": str(slot), "reader": self.entry.title},
        )

    # ---- enrollment ----------------------------------------------------

    @callback
    def _resolve_enrollment(
        self, kind: str, finger_id: int | None, scan_num: int | None
    ) -> None:
        pending = self._pending
        if pending is None or pending.future.done():
            return
        if finger_id is not None and finger_id != pending.slot:
            return
        if kind == EVENT_ENROLL_SCAN:
            pending.scans = scan_num or pending.scans + 1
            if pending.on_scan:
                pending.on_scan(pending.scans)
        elif kind == EVENT_ENROLL_DONE:
            pending.future.set_result(pending.slot)
        elif kind == EVENT_ENROLL_FAILED:
            pending.future.set_exception(
                EnrollmentFailed(f"Enrollment of slot {pending.slot} failed")
            )

    def free_slot(self) -> int:
        """Lowest slot neither mapped nor seen holding an unknown print.

        The reader can't list its slots, so prints enrolled outside HA are only
        known once they match (and raise an unknown_slot repair issue).
        """
        issues = ir.async_get(self.hass)
        for slot in range(1, self.capacity + 1):
            if slot in self._index:
                continue
            if issues.async_get_issue(DOMAIN, self._issue_id(slot)):
                continue
            return slot
        raise ServiceValidationError(
            translation_domain=DOMAIN, translation_key="reader_full"
        )

    async def async_enroll(
        self,
        subentry_id: str,
        finger: str,
        num_scans: int = 2,
        timeout: float = ENROLL_TIMEOUT,
        on_scan: Callable[[int], None] | None = None,
        replace: bool = False,
    ) -> int:
        """Enroll a finger for a user; return the slot used.

        An enrolled finger is refused unless `replace`: it is then enrolled
        again in its own slot. The reader only overwrites the stored print
        when the new enrollment succeeds.
        """
        self._require(ACTION_ENROLL)
        if EVENT_ENROLL_DONE not in self.events:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="enroll_events_missing"
            )
        sub = self.entry.subentries.get(subentry_id)
        if sub is None:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="unknown_user"
            )
        old = sub.data.get(CONF_FINGERS, {}).get(finger)
        if old is not None and not replace:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="finger_already_enrolled",
                translation_placeholders={"user": sub.title, "finger": finger},
            )
        if self._enroll_lock.locked():
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="enroll_in_progress"
            )
        async with self._enroll_lock:
            slot = int(old) if old is not None else self.free_slot()
            future: asyncio.Future[int] = self.hass.loop.create_future()
            self._pending = PendingEnrollment(
                slot, num_scans, future, subentry_id=subentry_id, finger=finger
            )
            self._pending.on_scan = on_scan
            try:
                await self._async_call(
                    ACTION_ENROLL, finger_id=slot, num_scans=num_scans
                )
                async with asyncio.timeout(timeout):
                    await future
            except TimeoutError:
                if ACTION_CANCEL_ENROLL in self.actions:
                    await self._async_call(ACTION_CANCEL_ENROLL)
                raise EnrollmentFailed(f"Enrollment of slot {slot} timed out") from None
            finally:
                self._pending = None
            self._set_finger(subentry_id, finger, slot)
            return slot

    @callback
    def _set_finger(self, subentry_id: str, finger: str, slot: int | None) -> None:
        sub = self.entry.subentries[subentry_id]
        fingers = dict(sub.data.get(CONF_FINGERS, {}))
        if slot is None:
            fingers.pop(finger, None)
        else:
            # A slot belongs to a single finger.
            for other in self.users():
                if other.subentry_id != subentry_id:
                    others = dict(other.data.get(CONF_FINGERS, {}))
                    if slot in others.values():
                        self._index.pop(slot, None)
                        self.hass.config_entries.async_update_subentry(
                            self.entry,
                            other,
                            data=other.data
                            | {
                                CONF_FINGERS: {
                                    k: v for k, v in others.items() if v != slot
                                }
                            },
                        )
            fingers[finger] = slot
            self._index[slot] = Slot(subentry_id, finger)
        self.hass.config_entries.async_update_subentry(
            self.entry, sub, data=sub.data | {CONF_FINGERS: fingers}
        )

    @callback
    def async_assign(self, subentry_id: str, finger: str, slot: int) -> None:
        """Map an already-enrolled slot to a user's finger."""
        self._set_finger(subentry_id, finger, slot)

    async def async_cancel_enroll(self) -> None:
        """Cancel a running enrollment."""
        self._require(ACTION_CANCEL_ENROLL)
        await self._async_call(ACTION_CANCEL_ENROLL)
        if self._pending and not self._pending.future.done():
            self._pending.future.set_exception(EnrollmentFailed("Enrollment cancelled"))

    async def async_delete_slot(self, slot: int) -> None:
        """Delete a slot on the reader and its mapping."""
        self._require(ACTION_DELETE)
        await self._async_call(ACTION_DELETE, finger_id=slot)
        if (mapped := self._index.pop(slot, None)) is not None:
            self._set_finger(mapped.subentry_id, mapped.finger, None)

    async def async_delete_all(self) -> None:
        """Wipe the reader and every mapping."""
        self._require(ACTION_DELETE_ALL)
        await self._async_call(ACTION_DELETE_ALL)
        self._index.clear()
        for sub in self.users():
            if sub.data.get(CONF_FINGERS):
                self.hass.config_entries.async_update_subentry(
                    self.entry, sub, data=sub.data | {CONF_FINGERS: {}}
                )

    async def async_led(self, state: int, color: int, speed: int, count: int) -> None:
        """Drive the aura LED."""
        self._require(ACTION_LED_CONTROL)
        await self._async_call(
            ACTION_LED_CONTROL, state=state, color=color, speed=speed, count=count
        )

    # ---- ESP calls -----------------------------------------------------

    def _require(self, action: str) -> None:
        if action not in self.actions:
            raise ServiceValidationError(
                translation_domain=DOMAIN,
                translation_key="action_not_mapped",
                translation_placeholders={"action": action},
            )

    async def _async_call(self, action: str, **data: Any) -> None:
        service = (
            service_prefix(self.entry.data[CONF_DEVICE_NAME]) + self.actions[action]
        )
        if not self.hass.services.has_service(ESPHOME_DOMAIN, service):
            raise HomeAssistantError(
                translation_domain=DOMAIN,
                translation_key="esp_unavailable",
                translation_placeholders={"service": f"{ESPHOME_DOMAIN}.{service}"},
            )
        # Filter to params the reader actually declared (None = unknown → send all).
        allowed = self.action_params.get(action)
        if allowed is not None:
            data = {k: v for k, v in data.items() if k in allowed}
        await self.hass.services.async_call(
            ESPHOME_DOMAIN, service, data, blocking=True
        )


def finger_identifier(subentry_id: str, finger: str) -> tuple[str, str]:
    """Device identifier of a user's finger."""
    return (DOMAIN, f"{subentry_id}_{finger}")


def _int(value: Any) -> int | None:
    """ESPHome sends event data as strings."""
    if value is None or value == "":
        return None
    return int(float(value))
