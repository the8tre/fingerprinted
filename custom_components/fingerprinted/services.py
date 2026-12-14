"""Actions exposed by Fingerprinted."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import (
    HomeAssistant,
    ServiceCall,
    ServiceResponse,
    SupportsResponse,
    callback,
)
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv, device_registry as dr
import probatio

from .const import (
    CONF_PERSON,
    CONF_USER_NAME,
    DOMAIN,
    ENROLL_TIMEOUT,
    FINGERS,
    LED_COLORS,
    LED_STATES,
)
from .reader import FingerprintReader

ATTR_READER = "reader"
ATTR_USER = "user"
ATTR_FINGER = "finger"
ATTR_FINGER_ID = "finger_id"

_READER = {probatio.Optional(ATTR_READER): cv.string}

ENROLL_SCHEMA = probatio.Schema(
    {
        **_READER,
        probatio.Required(ATTR_USER): cv.string,
        probatio.Required(ATTR_FINGER): probatio.In(FINGERS),
        probatio.Optional("num_scans", default=2): probatio.All(
            probatio.Coerce(int), probatio.Range(1, 6)
        ),
        probatio.Optional("timeout", default=ENROLL_TIMEOUT): probatio.All(
            probatio.Coerce(int), probatio.Range(10, 300)
        ),
        probatio.Optional("replace", default=False): cv.boolean,
    }
)
DELETE_SCHEMA = probatio.All(
    probatio.Schema(
        {
            **_READER,
            probatio.Optional(ATTR_USER): cv.string,
            probatio.Optional(ATTR_FINGER): probatio.In(FINGERS),
            probatio.Optional(ATTR_FINGER_ID): probatio.All(
                probatio.Coerce(int), probatio.Range(min=0)
            ),
        }
    ),
    cv.has_at_least_one_key(ATTR_FINGER_ID, ATTR_USER),
)
DELETE_ALL_SCHEMA = probatio.Schema({**_READER, probatio.Required("confirm"): True})
READER_SCHEMA = probatio.Schema(_READER)
LED_SCHEMA = probatio.Schema(
    {
        **_READER,
        probatio.Optional("state", default="flashing"): probatio.In(LED_STATES),
        probatio.Optional("color", default="blue"): probatio.In(LED_COLORS),
        probatio.Optional("speed", default=100): probatio.All(
            probatio.Coerce(int), probatio.Range(0, 255)
        ),
        probatio.Optional("count", default=0): probatio.All(
            probatio.Coerce(int), probatio.Range(0, 255)
        ),
    }
)


def _error(key: str, **placeholders: str) -> ServiceValidationError:
    return ServiceValidationError(
        translation_domain=DOMAIN,
        translation_key=key,
        translation_placeholders=placeholders or None,
    )


@callback
def _get_reader(hass: HomeAssistant, call: ServiceCall) -> FingerprintReader:
    """Resolve the reader (device id) targeted by a call."""
    loaded = [
        e
        for e in hass.config_entries.async_entries(DOMAIN)
        if e.state is ConfigEntryState.LOADED
    ]
    if (device_id := call.data.get(ATTR_READER)) is None:
        if len(loaded) != 1:
            raise _error("reader_required")
        return loaded[0].runtime_data
    device = dr.async_get(hass).async_get(device_id)
    if device is not None:
        # The reader device, or one of its user devices.
        for entry in loaded:
            if device.config_entry_id == entry.entry_id:
                return entry.runtime_data
    raise _error("unknown_reader", reader=device_id)


def _find_user(reader: FingerprintReader, user: str) -> str:
    """Resolve a user by subentry id, person entity id or name."""
    wanted = user.casefold()
    for sub in reader.users():
        if wanted in (
            sub.subentry_id.casefold(),
            sub.title.casefold(),
            str(sub.data.get(CONF_USER_NAME, "")).casefold(),
            str(sub.data.get(CONF_PERSON) or "").casefold(),
        ):
            return sub.subentry_id
    raise _error("unknown_user")


@callback
def async_setup_services(hass: HomeAssistant) -> None:
    """Register Fingerprinted actions."""

    async def enroll(call: ServiceCall) -> ServiceResponse:
        reader = _get_reader(hass, call)
        subentry_id = _find_user(reader, call.data[ATTR_USER])
        slot = await reader.async_enroll(
            subentry_id,
            call.data[ATTR_FINGER],
            call.data["num_scans"],
            call.data["timeout"],
            replace=call.data["replace"],
        )
        return {ATTR_FINGER_ID: slot}

    async def cancel_enroll(call: ServiceCall) -> None:
        await _get_reader(hass, call).async_cancel_enroll()

    async def delete(call: ServiceCall) -> None:
        reader = _get_reader(hass, call)
        if (slot := call.data.get(ATTR_FINGER_ID)) is None:
            if ATTR_FINGER not in call.data:
                raise _error("finger_required")
            subentry_id = _find_user(reader, call.data[ATTR_USER])
            slot = next(
                (
                    s
                    for s, m in reader.index.items()
                    if m.subentry_id == subentry_id
                    and m.finger == call.data[ATTR_FINGER]
                ),
                None,
            )
            if slot is None:
                raise _error("finger_not_enrolled")
        await reader.async_delete_slot(slot)

    async def delete_all(call: ServiceCall) -> None:
        await _get_reader(hass, call).async_delete_all()

    async def led_control(call: ServiceCall) -> None:
        await _get_reader(hass, call).async_led(
            LED_STATES[call.data["state"]],
            LED_COLORS[call.data["color"]],
            call.data["speed"],
            call.data["count"],
        )

    hass.services.async_register(
        DOMAIN,
        "enroll",
        enroll,
        ENROLL_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
    hass.services.async_register(DOMAIN, "cancel_enroll", cancel_enroll, READER_SCHEMA)
    hass.services.async_register(DOMAIN, "delete", delete, DELETE_SCHEMA)
    hass.services.async_register(DOMAIN, "delete_all", delete_all, DELETE_ALL_SCHEMA)
    hass.services.async_register(DOMAIN, "led_control", led_control, LED_SCHEMA)
