"""Automation triggers: fingerprinted.matched, .unknown_finger, .enrolled, ..."""

from __future__ import annotations

from typing import Any, cast, override

from homeassistant.const import CONF_OPTIONS
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers import config_validation as cv, device_registry as dr
from homeassistant.helpers.trigger import (
    Trigger,
    TriggerActionRunner,
    TriggerConfig,
    TriggerNotTriggeredReporter,
)
from homeassistant.helpers.typing import ConfigType
import probatio

from .const import (
    EVENT_ENROLL_DONE,
    EVENT_ENROLL_FAILED,
    EVENT_MATCHED,
    EVENT_UNMATCHED,
    FINGERPRINTED_EVENT,
    FINGERS,
)

CONF_USERS = "users"
CONF_FINGERS_FILTER = "fingerprints"
CONF_READERS = "readers"

STR_LIST = probatio.All(probatio.EnsureList(), [cv.string])

USERS_OPTION = probatio.Optional(CONF_USERS, default=list)
FINGERS_OPTION = probatio.Optional(CONF_FINGERS_FILTER, default=list)
_READERS = probatio.Optional(CONF_READERS, default=list)
FINGER_LIST = probatio.All(probatio.EnsureList(), [probatio.In(FINGERS)])


def options_schema(options: dict[probatio.Marker, Any]) -> probatio.Schema:
    return probatio.Schema({probatio.Optional(CONF_OPTIONS, default=dict): options})


def user_matches(hass: HomeAssistant, users: list[str], data: dict[str, Any]) -> bool:
    """Whether enriched event data belongs to one of `users` (empty: anyone).

    Each entry may be a user device id (what the editor's picker stores), a
    person entity id, a user subentry id, or a user name (case-insensitive).
    """
    if not users:
        return True
    subentry_id = data.get("user_id")
    if subentry_id is None:
        return False
    dev_reg = dr.async_get(hass)
    for wanted in users:
        device = dev_reg.async_get(wanted)
        if device is not None and device.config_subentry_id == subentry_id:
            return True
        if wanted in (data.get("person_entity_id"), subentry_id):
            return True
        if wanted.casefold() == str(data.get("user_name") or "").casefold():
            return True
    return False


class _FingerprintedTrigger(Trigger):
    """Fires on enriched reader events (the fingerprinted_event bus event)."""

    _schema: probatio.Schema = options_schema({_READERS: STR_LIST})

    def __init__(self, hass: HomeAssistant, config: TriggerConfig) -> None:
        """Initialize the trigger."""
        super().__init__(hass, config)
        options = config.options or {}
        self._users: list[str] = options.get(CONF_USERS, [])
        self._fingers: set[str] = set(options.get(CONF_FINGERS_FILTER, []))
        self._readers: set[str] = set(options.get(CONF_READERS, []))

    @override
    @classmethod
    async def async_validate_config(
        cls, hass: HomeAssistant, config: ConfigType
    ) -> ConfigType:
        """Validate the trigger options."""
        return cast(ConfigType, cls._schema(config))

    def matches(self, data: dict[str, Any]) -> bool:
        """Whether an enriched event matches the trigger kind."""
        raise NotImplementedError

    def description(self, data: dict[str, Any]) -> str:
        """Trace description."""
        raise NotImplementedError

    @override
    async def async_attach_runner(
        self,
        run_action: TriggerActionRunner,
        did_not_trigger: TriggerNotTriggeredReporter | None = None,
    ) -> CALLBACK_TYPE:
        """Listen to enriched reader events."""

        @callback
        def _on_event(event: Event) -> None:
            data = dict(event.data)
            if not self.matches(data):
                return
            if self._readers and data.get("reader_device_id") not in self._readers:
                return
            if self._fingers and data.get("finger") not in self._fingers:
                return
            if not user_matches(self._hass, self._users, data):
                return
            run_action(data, self.description(data), event.context)

        return self._hass.bus.async_listen(FINGERPRINTED_EVENT, _on_event)


def _who(data: dict[str, Any]) -> str:
    return f"{data.get('user_name')} ({data.get('finger')})"


class MatchedTrigger(_FingerprintedTrigger):
    """A known user's finger matched."""

    _schema = options_schema(
        {USERS_OPTION: STR_LIST, FINGERS_OPTION: FINGER_LIST, _READERS: STR_LIST}
    )

    def matches(self, data: dict[str, Any]) -> bool:
        """Match of an enrolled finger."""
        return data.get("type") == EVENT_MATCHED and data.get("user_id") is not None

    def description(self, data: dict[str, Any]) -> str:
        """Trace description."""
        return f"fingerprint of {_who(data)} matched"


class UnknownFingerTrigger(_FingerprintedTrigger):
    """A finger the reader doesn't know, or a print not assigned to a user."""

    def matches(self, data: dict[str, Any]) -> bool:
        """Unmatched, or matched an unassigned slot."""
        return data.get("type") == EVENT_UNMATCHED or (
            data.get("type") == EVENT_MATCHED and data.get("user_id") is None
        )

    def description(self, data: dict[str, Any]) -> str:
        """Trace description."""
        if data.get("finger_id") is not None:
            return f"unassigned fingerprint in slot {data['finger_id']} matched"
        return "unknown finger"


class EnrolledTrigger(_FingerprintedTrigger):
    """A finger was enrolled."""

    _schema = options_schema(
        {USERS_OPTION: STR_LIST, FINGERS_OPTION: FINGER_LIST, _READERS: STR_LIST}
    )

    def matches(self, data: dict[str, Any]) -> bool:
        """Enrollment done."""
        return data.get("type") == EVENT_ENROLL_DONE

    def description(self, data: dict[str, Any]) -> str:
        """Trace description."""
        return f"fingerprint of {_who(data)} enrolled"


class EnrollmentFailedTrigger(_FingerprintedTrigger):
    """An enrollment failed."""

    _schema = options_schema({USERS_OPTION: STR_LIST, _READERS: STR_LIST})

    def matches(self, data: dict[str, Any]) -> bool:
        """Enrollment failed."""
        return data.get("type") == EVENT_ENROLL_FAILED

    def description(self, data: dict[str, Any]) -> str:
        """Trace description."""
        return f"enrollment of {_who(data)} failed"


TRIGGERS: dict[str, type[Trigger]] = {
    "matched": MatchedTrigger,
    "unknown_finger": UnknownFingerTrigger,
    "enrolled": EnrolledTrigger,
    "enrollment_failed": EnrollmentFailedTrigger,
}


async def async_get_triggers(hass: HomeAssistant) -> dict[str, type[Trigger]]:
    """Return the Fingerprinted triggers."""
    return TRIGGERS
