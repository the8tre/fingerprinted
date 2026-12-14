"""Fixtures for Fingerprinted tests."""

from __future__ import annotations

from homeassistant.config_entries import ConfigSubentryData
from homeassistant.core import HomeAssistant
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.fingerprinted.const import (
    CONF_ACTIONS,
    CONF_CAPACITY,
    CONF_DEVICE_NAME,
    CONF_ESPHOME_DEVICE_ID,
    CONF_ESPHOME_ENTRY_ID,
    CONF_EVENTS,
    CONF_FINGERS,
    CONF_KIND,
    CONF_PERSON,
    CONF_USER_NAME,
    DOMAIN,
    KIND_NAME,
    SUBENTRY_USER,
)

from .fake_esp import DEVICE_NAME, EVENTS, PREFIX, FakeFingerprintReader

__all__ = ["EVENTS", "PREFIX", "FakeFingerprintReader"]

ACTIONS = {
    "enroll": "enroll",
    "cancel_enroll": "cancel_enroll",
    "delete": "delete",
    "delete_all": "delete_all",
    "led_control": "rgb",
}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Enable custom integrations in all tests."""
    return


@pytest.fixture
def esp(hass: HomeAssistant) -> FakeFingerprintReader:
    """Fake D1 mini reader. Slot 3 is Alice's; 120/121 are enrolled outside HA, as on the real one."""
    fake = FakeFingerprintReader(hass, slots={3, 120, 121})
    fake.install()
    return fake


def user_subentry(
    name: str, fingers: dict[str, int] | None = None, person: str | None = None
) -> ConfigSubentryData:
    """Build a user subentry."""
    return ConfigSubentryData(
        data={
            CONF_KIND: KIND_NAME,
            CONF_PERSON: person,
            CONF_USER_NAME: name,
            CONF_FINGERS: fingers or {},
        },
        subentry_type=SUBENTRY_USER,
        title=name,
        unique_id=person or f"name:{name.casefold()}",
    )


@pytest.fixture
def reader_entry(esp: FakeFingerprintReader) -> MockConfigEntry:
    """Configured reader with one user (Alice, right index in slot 3)."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="Fingerprint reader",
        unique_id=esp.device_id,
        data={
            CONF_ESPHOME_ENTRY_ID: esp.entry.entry_id,
            CONF_ESPHOME_DEVICE_ID: esp.device_id,
            CONF_DEVICE_NAME: DEVICE_NAME,
        },
        options={CONF_ACTIONS: ACTIONS, CONF_EVENTS: EVENTS, CONF_CAPACITY: 200},
        subentries_data=[user_subentry("Alice", {"right_index": 3})],
    )


@pytest.fixture
async def loaded(hass: HomeAssistant, reader_entry: MockConfigEntry) -> MockConfigEntry:
    """Set up the reader entry."""
    reader_entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(reader_entry.entry_id)
    await hass.async_block_till_done()
    return reader_entry
