"""Automation condition: fingerprinted.scanned_by.

Checks the fingerprint scan that started the automation (a Fingerprinted
trigger, or an event trigger on `fingerprinted_event`) against a list of users
and/or fingers, so automations can branch without templates.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Unpack, cast, override

from homeassistant.core import HomeAssistant
from homeassistant.helpers.condition import (
    Condition,
    ConditionCheckParams,
    ConditionConfig,
)
from homeassistant.helpers.typing import ConfigType

from .const import FINGERPRINTED_EVENT
from .trigger import (
    CONF_FINGERS_FILTER,
    CONF_USERS,
    FINGER_LIST,
    FINGERS_OPTION,
    STR_LIST,
    USERS_OPTION,
    options_schema,
    user_matches,
)


def scan_data(variables: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """Enriched scan data of the trigger that started the run, if any."""
    trigger = (variables or {}).get("trigger")
    if not isinstance(trigger, Mapping):
        return None
    if "reader_device_id" in trigger:  # a Fingerprinted trigger
        return dict(trigger)
    event = trigger.get("event")  # an event trigger on fingerprinted_event
    if getattr(event, "event_type", None) == FINGERPRINTED_EVENT:
        return dict(event.data)
    return None


class ScannedByCondition(Condition):
    """The scan came from one of the users and/or fingers."""

    _schema = options_schema({USERS_OPTION: STR_LIST, FINGERS_OPTION: FINGER_LIST})

    def __init__(self, hass: HomeAssistant, config: ConditionConfig) -> None:
        """Initialize the condition."""
        super().__init__(hass, config)
        options = config.options or {}
        self._users: list[str] = options.get(CONF_USERS, [])
        self._fingers: set[str] = set(options.get(CONF_FINGERS_FILTER, []))

    @override
    @classmethod
    async def async_validate_config(
        cls, hass: HomeAssistant, config: ConfigType
    ) -> ConfigType:
        """Validate the condition options."""
        return cast(ConfigType, cls._schema(config))

    @property
    @override
    def needs_polling(self) -> bool:
        """The result only depends on the run's trigger data."""
        return False

    @override
    def _async_check(self, **kwargs: Unpack[ConditionCheckParams]) -> bool:
        """Check the scan that started the run."""
        data = scan_data(cast(Mapping[str, Any] | None, kwargs.get("variables")))
        if data is None or data.get("user_id") is None:
            return False
        if self._fingers and data.get("finger") not in self._fingers:
            return False
        return user_matches(self._hass, self._users, data)


CONDITIONS: dict[str, type[Condition]] = {"scanned_by": ScannedByCondition}


async def async_get_conditions(hass: HomeAssistant) -> dict[str, type[Condition]]:
    """Return the Fingerprinted conditions."""
    return CONDITIONS
