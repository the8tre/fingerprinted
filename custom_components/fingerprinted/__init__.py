"""The Fingerprinted integration."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import (
    config_validation as cv,
    device_registry as dr,
    translation,
)
from homeassistant.helpers.typing import ConfigType

from .const import CONF_ESPHOME_DEVICE_ID, DOMAIN, LOGGER
from .reader import FingerprintReader
from .services import async_setup_services

PLATFORMS: list[Platform] = [Platform.EVENT, Platform.SENSOR]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

type FingerprintedConfigEntry = ConfigEntry[FingerprintReader]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register integration-wide actions."""
    async_setup_services(hass)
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
    reader.async_subentries_changed()


async def async_unload_entry(
    hass: HomeAssistant, entry: FingerprintedConfigEntry
) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
