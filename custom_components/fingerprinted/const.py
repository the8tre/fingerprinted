"""Constants for the Fingerprinted integration."""

from __future__ import annotations

from logging import Logger, getLogger
from typing import Final

LOGGER: Logger = getLogger(__package__)

DOMAIN: Final = "fingerprinted"
DEFAULT_NAME: Final = "Fingerprint reader"
ESPHOME_DOMAIN: Final = "esphome"

SUBENTRY_USER: Final = "user"

# Config entry data
CONF_ESPHOME_ENTRY_ID: Final = "esphome_entry_id"
CONF_ESPHOME_DEVICE_ID: Final = "esphome_device_id"
CONF_DEVICE_NAME: Final = "device_name"

# Config entry options
CONF_ACTIONS: Final = "actions"
CONF_ACTION_PARAMS: Final = "action_params"
CONF_EVENTS: Final = "events"
CONF_CAPACITY: Final = "capacity"
DEFAULT_CAPACITY: Final = 200

# Known sensor capacities; used as presets in the capacity selector.
SENSOR_CAPACITIES: Final = {
    "R503 / R503-RGB": 200,
    "R503S": 150,
    "R307": 1000,
    "ZFM-20": 162,
    "FPC2532": 30,
}

# Subentry data
CONF_KIND: Final = "kind"
CONF_PERSON: Final = "person_entity_id"
CONF_USER_NAME: Final = "name"
CONF_FINGERS: Final = "fingers"
KIND_PERSON: Final = "person"
KIND_NAME: Final = "name"

# Logical events emitted by the ESP
EVENT_MATCHED: Final = "matched"
EVENT_UNMATCHED: Final = "unmatched"
EVENT_ENROLL_SCAN: Final = "enrollment_scan"
EVENT_ENROLL_DONE: Final = "enrollment_done"
EVENT_ENROLL_FAILED: Final = "enrollment_failed"

EVENT_KINDS: Final = (
    EVENT_MATCHED,
    EVENT_UNMATCHED,
    EVENT_ENROLL_SCAN,
    EVENT_ENROLL_DONE,
    EVENT_ENROLL_FAILED,
)

# Default ESP event suffix: esphome.<device_name>_<suffix>
EVENT_DEFAULT_SUFFIX: Final = {
    EVENT_MATCHED: "finger_scan_matched",
    EVENT_UNMATCHED: "finger_scan_unmatched",
    EVENT_ENROLL_SCAN: "enrollment_scan",
    EVENT_ENROLL_DONE: "enrollment_done",
    EVENT_ENROLL_FAILED: "enrollment_failed",
}

# Keys the ESP must send in each event's data
EVENT_REQUIRED_KEYS: Final = {
    EVENT_MATCHED: ("finger_id", "confidence"),
    EVENT_UNMATCHED: (),
    EVENT_ENROLL_SCAN: ("finger_id", "scan_num"),
    EVENT_ENROLL_DONE: ("finger_id",),
    EVENT_ENROLL_FAILED: ("finger_id",),
}

# Logical actions provided by the ESP (as ESPHome API services)
ACTION_ENROLL: Final = "enroll"
ACTION_CANCEL_ENROLL: Final = "cancel_enroll"
ACTION_DELETE: Final = "delete"
ACTION_DELETE_ALL: Final = "delete_all"
ACTION_LED_CONTROL: Final = "led_control"

ACTION_KINDS: Final = (
    ACTION_ENROLL,
    ACTION_CANCEL_ENROLL,
    ACTION_DELETE,
    ACTION_DELETE_ALL,
    ACTION_LED_CONTROL,
)

ACTION_PARAMS: Final = {
    ACTION_ENROLL: ("finger_id", "num_scans"),
    ACTION_CANCEL_ENROLL: (),
    ACTION_DELETE: ("finger_id",),
    ACTION_DELETE_ALL: (),
    ACTION_LED_CONTROL: ("state", "speed", "color", "count"),
}

# Params the integration handles gracefully when absent (not flagged as missing).
ACTION_OPTIONAL_PARAMS: Final = {
    ACTION_ENROLL: ("num_scans",),
}

# ESP service names recognised for each logical action (first match wins)
ACTION_ALIASES: Final = {
    ACTION_ENROLL: ("enroll", "enroll_finger", "fingerprint_enroll"),
    ACTION_CANCEL_ENROLL: ("cancel_enroll", "cancel_enrollment", "enroll_cancel"),
    ACTION_DELETE: ("delete", "delete_finger", "fingerprint_delete"),
    ACTION_DELETE_ALL: ("delete_all", "delete_all_fingers", "fingerprint_delete_all"),
    ACTION_LED_CONTROL: (
        "led_control",
        "aura_led_control",
        "aura_led",
        "led",
        "rgb",
        "aura",
    ),
}

# Bus event fired with enriched data
FINGERPRINTED_EVENT: Final = "fingerprinted_event"

ENROLL_TIMEOUT: Final = 60
LISTEN_SECONDS: Final = 30

FINGERS: Final = (
    "left_thumb",
    "left_index",
    "left_middle",
    "left_ring",
    "left_little",
    "right_thumb",
    "right_index",
    "right_middle",
    "right_ring",
    "right_little",
)

# fingerprint_grow aura LED codes (esphome/components/fingerprint_grow)
LED_STATES: Final = {
    "breathing": 1,
    "flashing": 2,
    "always_on": 3,
    "always_off": 4,
    "gradual_on": 5,
    "gradual_off": 6,
}
LED_COLORS: Final = {
    "red": 1,
    "blue": 2,
    "purple": 3,
    "green": 4,
    "yellow": 5,
    "cyan": 6,
    "white": 7,
}
