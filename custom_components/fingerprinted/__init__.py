"""The Fingerprinted integration."""

from __future__ import annotations

from homeassistant.components.frontend import DATA_EXTRA_MODULE_URL
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import (
    config_validation as cv,
    device_registry as dr,
    translation,
)
from homeassistant.helpers.typing import ConfigType

from .const import CONF_ESPHOME_DEVICE_ID, CONF_FINGERS, DOMAIN, LOGGER
from .reader import FingerprintReader, finger_identifier
from .services import async_setup_services

PLATFORMS: list[Platform] = [Platform.EVENT, Platform.SENSOR]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type FingerprintedConfigEntry = ConfigEntry[FingerprintReader]

_CARD_URL = f"/{DOMAIN}/fingerprinted-card.js"


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register integration-wide actions."""
    async_setup_services(hass)
    if hass.http is not None:
        await hass.http.async_register_static_paths(
            [
                StaticPathConfig(
                    _CARD_URL,
                    hass.config.path(
                        f"custom_components/{DOMAIN}/www/fingerprinted-card.js"
                    ),
                    cache_headers=False,
                )
            ]
        )
    if DATA_EXTRA_MODULE_URL in hass.data:
        hass.data[DATA_EXTRA_MODULE_URL].add(_CARD_URL)
    return True


async def async_setup_entry(
    hass: HomeAssistant, entry: FingerprintedConfigEntry
) -> bool:
    """Set up a fingerprint reader from a config entry."""
    dev_reg = dr.async_get(hass)
    esp = dev_reg.async_get(entry.data[CONF_ESPHOME_DEVICE_ID])
    if esp is None:
        LOGGER.warning(
            "ESPHome device for %s is gone; events can't be filtered by device",
            entry.title,
        )
    device = dev_reg.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, entry.entry_id)},
        name=entry.title,
        manufacturer="Fingerprinted",
        model="Fingerprint reader",
        via_device_id=esp.id if esp else None,
    )

    reader = FingerprintReader(
        hass, entry, device_id=device.id, options_snapshot=dict(entry.options)
    )
    entry.runtime_data = reader
    # Finger device names are translated (device.<finger>.name).
    await translation.async_get_translations(
        hass, hass.config.language, "device", {DOMAIN}
    )
    reader.async_sync_devices()
    for unsub in reader.async_start():
        entry.async_on_unload(unsub)
    entry.async_on_unload(reader.async_stop)
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def _async_update_listener(
    hass: HomeAssistant, entry: FingerprintedConfigEntry
) -> None:
    """Reload on mapping change; otherwise only users/fingers changed."""
    reader = entry.runtime_data
    if dict(entry.options) != reader.options_snapshot:
        hass.config_entries.async_schedule_reload(entry.entry_id)
        return
    dev_reg = dr.async_get(hass)
    device = dev_reg.async_get(reader.device_id)
    if device is not None and device.name != entry.title and not device.name_by_user:
        dev_reg.async_update_device(reader.device_id, name=entry.title)
    reader.async_subentries_changed()


async def async_remove_config_entry_device(
    hass: HomeAssistant,
    entry: FingerprintedConfigEntry,
    device_entry: dr.DeviceEntry,
) -> bool:
    """Allow removing a finger child device from the UI."""
    # Only finger child devices are removable this way; identify by subentry.
    for sub in entry.subentries.values():
        finger_ids = {
            finger_identifier(sub.subentry_id, f)
            for f in sub.data.get(CONF_FINGERS, {})
        }
        matched = finger_ids & device_entry.identifiers
        if not matched:
            continue
        # Find which finger this device represents and remove it from subentry data.
        finger = next(
            f
            for f in sub.data.get(CONF_FINGERS, {})
            if finger_identifier(sub.subentry_id, f) in matched
        )
        fingers = dict(sub.data[CONF_FINGERS])
        del fingers[finger]
        hass.config_entries.async_update_subentry(
            entry, sub, data={**sub.data, CONF_FINGERS: fingers}
        )
        return True
    return False


async def async_unload_entry(
    hass: HomeAssistant, entry: FingerprintedConfigEntry
) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
