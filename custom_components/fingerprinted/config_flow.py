"""Config, options and user subentry flows for Fingerprinted."""

from __future__ import annotations

import asyncio
from typing import Any

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigEntryState,
    ConfigFlow,
    ConfigFlowResult,
    ConfigSubentryFlow,
    OptionsFlow,
    SubentryFlowResult,
)
from homeassistant.const import CONF_NAME, MATCH_ALL
from homeassistant.core import Event, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr, translation
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectOptionDict,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
)
import probatio

from . import const
from .const import (
    ACTION_DELETE_ALL,
    ACTION_ENROLL,
    ACTION_KINDS,
    CONF_ACTION_PARAMS,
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
    DEFAULT_CAPACITY,
    DEFAULT_NAME,
    DOMAIN,
    EVENT_KINDS,
    EVENT_REQUIRED_KEYS,
    FINGERS,
    KIND_NAME,
    KIND_PERSON,
    SENSOR_CAPACITIES,
    SUBENTRY_USER,
)
from .discovery import (
    Candidate,
    async_candidates,
    default_events,
    detected_params,
    guess_actions,
    guess_event_kind,
    missing_params,
    node_services,
)

NOT_MAPPED = "-"
CONF_DEVICE = "device"
CONF_LISTEN = "listen"


def _finger_selector(fingers: list[str] | tuple[str, ...] = FINGERS) -> SelectSelector:
    return SelectSelector(
        SelectSelectorConfig(
            options=list(fingers),
            translation_key="finger",
            mode=SelectSelectorMode.DROPDOWN,
        )
    )


class _MappingSteps:
    """Action/event mapping steps shared by the config and options flows."""

    hass: Any
    _device_name: str
    _esphome_device_id: str
    _actions: dict[str, str | None]
    _action_params: dict[str, list[str] | None]
    _events: dict[str, str]
    _capacity: int
    _captured: dict[str, set[str]]
    _listen_task: asyncio.Task[None] | None = None
    # First setup walks every page; the options flow edits one page and saves.
    _chain = True

    async def _async_finish(self) -> Any:
        raise NotImplementedError

    def _mapping(self) -> dict[str, Any]:
        return {
            CONF_ACTIONS: self._actions,
            CONF_ACTION_PARAMS: self._action_params,
            CONF_EVENTS: self._events,
            CONF_CAPACITY: self._capacity,
        }

    # -- actions -----------------------------------------------------

    async def async_step_actions(self, user_input: dict[str, Any] | None = None) -> Any:
        """Map ESP API services to logical actions."""
        errors: dict[str, str] = {}
        missing: list[str] = []
        if user_input is not None:
            actions = {
                kind: None
                if user_input.get(kind, NOT_MAPPED) == NOT_MAPPED
                else user_input[kind]
                for kind in ACTION_KINDS
            }
            for kind, service in actions.items():
                if service and (
                    params := missing_params(
                        self.hass, self._device_name, kind, service
                    )
                ):
                    errors[kind] = "missing_params"
                    missing.append(f"{service}: {', '.join(params)}")
            if not errors:
                self._actions = actions
                self._action_params = {
                    kind: detected_params(self.hass, self._device_name, kind, service)
                    if service
                    else None
                    for kind, service in actions.items()
                }
                try:
                    self._capacity = int(float(user_input[CONF_CAPACITY]))
                except ValueError, TypeError:
                    errors[CONF_CAPACITY] = "invalid_capacity"
            if not errors:
                if self._chain:
                    return await self.async_step_events()
                return await self._async_finish()

        services = node_services(self.hass, self._device_name)
        options = [SelectOptionDict(value=NOT_MAPPED, label="— not mapped —")] + [
            SelectOptionDict(value=s, label=s) for s in services
        ]
        selector = SelectSelector(
            SelectSelectorConfig(options=options, mode=SelectSelectorMode.DROPDOWN)
        )
        schema = {
            probatio.Required(
                kind, default=self._actions.get(kind) or NOT_MAPPED
            ): selector
            for kind in ACTION_KINDS
        }
        capacity_options = [
            SelectOptionDict(value=str(cap), label=f"{model} ({cap})")
            for model, cap in SENSOR_CAPACITIES.items()
        ]
        schema[probatio.Required(CONF_CAPACITY, default=str(self._capacity))] = (
            SelectSelector(
                SelectSelectorConfig(
                    options=capacity_options,
                    custom_value=True,
                    mode=SelectSelectorMode.DROPDOWN,
                )
            )
        )
        return self.async_show_form(  # type: ignore[attr-defined]
            step_id="actions",
            data_schema=probatio.Schema(schema),
            errors=errors,
            description_placeholders={
                "services": ", ".join(services) or "none",
                "missing": "; ".join(missing),
            },
        )

    # -- events ------------------------------------------------------

    async def async_step_events(self, user_input: dict[str, Any] | None = None) -> Any:
        """Enter (or capture) the ESP event names."""
        errors: dict[str, str] = {}
        if user_input is not None:
            events = {k: str(user_input.get(k) or "").strip() for k in EVENT_KINDS}
            for kind, name in events.items():
                if name and not name.startswith("esphome."):
                    errors[kind] = "invalid_event"
            if not errors:
                self._events = events
                if user_input.get(CONF_LISTEN):
                    return await self.async_step_listen()
                return await self._async_finish()
        return self._show_events_form(errors)

    def _show_events_form(self, errors: dict[str, str]) -> Any:
        schema: dict[Any, Any] = {
            probatio.Optional(
                kind, description={"suggested_value": self._events.get(kind)}
            ): TextSelector()
            for kind in EVENT_KINDS
        }
        schema[probatio.Required(CONF_LISTEN, default=False)] = BooleanSelector()
        return self.async_show_form(  # type: ignore[attr-defined]
            step_id="events",
            data_schema=probatio.Schema(schema),
            errors=errors,
            description_placeholders={"prefix": self._device_name.replace("-", "_")},
        )

    async def async_step_listen(self, user_input: dict[str, Any] | None = None) -> Any:
        """Capture ESP events while the user touches the reader."""
        if self._listen_task is None:
            self._captured = {}
            self._listen_task = self.hass.async_create_task(self._async_listen())
        if not self._listen_task.done():
            return self.async_show_progress(  # type: ignore[attr-defined]
                step_id="listen",
                progress_action="listen",
                description_placeholders={"seconds": str(const.LISTEN_SECONDS)},
                progress_task=self._listen_task,
            )
        self._listen_task = None
        return self.async_show_progress_done(next_step_id="pick_events")  # type: ignore[attr-defined]

    async def _async_listen(self) -> None:
        @callback
        def _capture(event: Event) -> None:
            if (
                event.event_type.startswith("esphome.")
                and event.data.get("device_id") == self._esphome_device_id
            ):
                self._captured.setdefault(event.event_type, set()).update(
                    k for k in event.data if k != "device_id"
                )

        unsub = self.hass.bus.async_listen(MATCH_ALL, _capture)
        try:
            await asyncio.sleep(const.LISTEN_SECONDS)
        finally:
            unsub()

    async def async_step_pick_events(
        self, user_input: dict[str, Any] | None = None
    ) -> Any:
        """Assign captured ESP events to logical events."""
        if not self._captured:
            return self._show_events_form({"base": "nothing_captured"})
        if user_input is not None:
            self._events = {
                k: "" if user_input.get(k, NOT_MAPPED) == NOT_MAPPED else user_input[k]
                for k in EVENT_KINDS
            }
            return await self._async_finish()

        names = sorted(self._captured)
        guesses = {guess_event_kind(n): n for n in names}
        warnings = []
        for name in names:
            kind = guess_event_kind(name)
            if kind and (
                lack := [
                    k
                    for k in EVENT_REQUIRED_KEYS[kind]
                    if k not in self._captured[name]
                ]
            ):
                warnings.append(f"{name} lacks {', '.join(lack)}")

        schema = {}
        for kind in EVENT_KINDS:
            current = self._events.get(kind) or NOT_MAPPED
            default = guesses.get(kind) or current
            options = [NOT_MAPPED, *names]
            if current not in options:
                options.append(current)
            schema[probatio.Required(kind, default=default)] = SelectSelector(
                SelectSelectorConfig(
                    options=options, custom_value=True, mode=SelectSelectorMode.DROPDOWN
                )
            )
        return self.async_show_form(  # type: ignore[attr-defined]
            step_id="pick_events",
            data_schema=probatio.Schema(schema),
            description_placeholders={
                "captured": "\n".join(
                    f"- `{n}` ({', '.join(sorted(self._captured[n])) or 'no data'})"
                    for n in names
                ),
                "warnings": "\n".join(f"- {w}" for w in warnings) or "none",
            },
        )


class FingerprintedConfigFlow(_MappingSteps, ConfigFlow, domain=DOMAIN):
    """Add a fingerprint reader attached to an ESPHome device."""

    VERSION = 1

    def __init__(self) -> None:
        """Initialize the flow."""
        self._candidates: dict[str, Candidate] = {}
        self._capacity = DEFAULT_CAPACITY
        self._actions = {}
        self._action_params = {}
        self._events = {}
        self._captured = {}
        self._title = ""
        self._esphome_entry_id = ""

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Re-map actions and events."""
        return FingerprintedOptionsFlow()

    @classmethod
    @callback
    def async_get_supported_subentry_types(
        cls, config_entry: ConfigEntry
    ) -> dict[str, type[ConfigSubentryFlow]]:
        """Users are subentries."""
        return {SUBENTRY_USER: UserSubentryFlow}

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Pick the ESPHome device the reader is attached to."""
        configured = {e.unique_id for e in self._async_current_entries()}
        all_candidates = async_candidates(self.hass)
        self._candidates = {c.device_id: c for c in all_candidates}
        if not self._candidates:
            return self.async_abort(reason="no_devices")

        errors: dict[str, str] = {}
        if user_input is not None:
            chosen = user_input[CONF_DEVICE]
            if chosen in configured:
                errors[CONF_DEVICE] = "already_configured"
            else:
                cand = self._candidates[chosen]
                await self.async_set_unique_id(cand.device_id)
                self._abort_if_unique_id_configured()
                self._title = str(
                    user_input.get(CONF_NAME)
                    or cand.title.replace("-", " ").replace("_", " ").title()
                ).strip()
                self._device_name = cand.device_name
                self._esphome_device_id = cand.device_id
                self._esphome_entry_id = cand.entry_id
                self._actions = guess_actions(cand.services)
                self._events = default_events(cand.device_name)
                return await self.async_step_actions()

        available = [c for c in all_candidates if c.device_id not in configured]
        if not available and not errors:
            return self.async_abort(reason="no_devices")

        def _opt(c: Candidate) -> SelectOptionDict:
            label = f"{c.title} ({c.score}/5 reader actions)"
            if c.device_id in configured:
                label += " ✓"
            return SelectOptionDict(value=c.device_id, label=label)

        options = [_opt(c) for c in available] + [
            _opt(c) for c in all_candidates if c.device_id in configured
        ]
        default_device = available[0].device_id if available else options[0]["value"]
        # Pre-fill the name from whichever candidate is currently selected.
        selected = self._candidates.get(
            user_input[CONF_DEVICE] if user_input else default_device
        )
        default_name = (
            selected.title.replace("-", " ").replace("_", " ").title()
            if selected
            else DEFAULT_NAME
        )
        return self.async_show_form(
            step_id="user",
            errors=errors,
            data_schema=probatio.Schema(
                {
                    probatio.Required(
                        CONF_DEVICE, default=default_device
                    ): SelectSelector(
                        SelectSelectorConfig(
                            options=options, mode=SelectSelectorMode.DROPDOWN
                        )
                    ),
                    probatio.Required(CONF_NAME, default=default_name): TextSelector(),
                }
            ),
        )

    async def _async_finish(self) -> ConfigFlowResult:
        return self.async_create_entry(
            title=self._title,
            data={
                CONF_ESPHOME_ENTRY_ID: self._esphome_entry_id,
                CONF_ESPHOME_DEVICE_ID: self._esphome_device_id,
                CONF_DEVICE_NAME: self._device_name,
            },
            options=self._mapping(),
        )


class FingerprintedOptionsFlow(_MappingSteps, OptionsFlow):
    """Edit the action/event mapping of a reader."""

    _chain = False

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Start from the current mapping: pick what to edit."""
        entry = self.config_entry
        self._device_name = entry.data[CONF_DEVICE_NAME]
        self._esphome_device_id = entry.data[CONF_ESPHOME_DEVICE_ID]
        self._actions = dict(entry.options.get(CONF_ACTIONS, {}))
        self._action_params = dict(entry.options.get(CONF_ACTION_PARAMS, {}))
        self._events = dict(entry.options.get(CONF_EVENTS, {}))
        self._capacity = int(entry.options.get(CONF_CAPACITY, DEFAULT_CAPACITY))
        self._captured = {}
        prefix = f"component.{DOMAIN}.options.step.events.data."
        labels = await translation.async_get_translations(
            self.hass, self.hass.config.language, "options", {DOMAIN}
        )
        menu_options = ["events", "listen", "actions"]
        if self._actions.get(ACTION_DELETE_ALL):
            menu_options.append("delete_all")
        return self.async_show_menu(
            step_id="init",
            menu_options=menu_options,
            description_placeholders={
                "events": "\n".join(
                    f"- {labels.get(prefix + kind, kind)}: "
                    f"`{self._events.get(kind) or '—'}`"
                    for kind in EVENT_KINDS
                )
            },
        )

    async def _async_finish(self) -> ConfigFlowResult:
        return self.async_create_entry(data=self._mapping())

    async def async_step_delete_all(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Confirm and execute delete_all on the reader."""
        errors: dict[str, str] = {}
        translations = await translation.async_get_translations(
            self.hass, self.hass.config.language, "options", {DOMAIN}
        )
        confirm_word: str = translations.get(
            f"component.{DOMAIN}.options.step.delete_all.data.confirm_word", "DELETE"
        )
        if user_input is not None:
            if user_input.get("confirm", "").strip().upper() == confirm_word.upper():
                try:
                    await self.config_entry.runtime_data.async_delete_all()
                except HomeAssistantError:
                    errors["base"] = "unavailable"
                else:
                    return await self._async_finish()
            else:
                errors["confirm"] = "wrong_confirmation"
        return self.async_show_form(
            step_id="delete_all",
            data_schema=probatio.Schema({probatio.Required("confirm"): TextSelector()}),
            errors=errors,
            description_placeholders={"confirm_word": confirm_word},
        )


class UserSubentryFlow(ConfigSubentryFlow):
    """Add a user and manage their fingers."""

    def __init__(self) -> None:
        """Initialize."""
        self._finger = ""
        self._num_scans = 2
        self._task: asyncio.Task[int] | None = None
        self._slot: int | None = None
        self._error = ""
        self._labels: dict[str, str] | None = None
        self._replace = False

    # -- add ---------------------------------------------------------

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Add a user: link an HA person, or enter a plain name."""
        return self.async_show_menu(step_id="user", menu_options=["person", "name"])

    async def async_step_person(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """User linked to a person: named after the person, and follows it."""
        linked = [
            p
            for sub in self._get_entry().subentries.values()
            if (p := sub.data.get(CONF_PERSON))
        ]
        errors: dict[str, str] = {}
        if user_input is not None:
            person = user_input[CONF_PERSON]
            state = self.hass.states.get(person)
            name = state.name if state else person
            if person in linked:
                errors["base"] = "already_configured"
            else:
                return self._create_user(name, person)
        return self.async_show_form(
            step_id="person",
            data_schema=probatio.Schema(
                {
                    probatio.Required(CONF_PERSON): EntitySelector(
                        EntitySelectorConfig(domain="person", exclude_entities=linked)
                    )
                }
            ),
            errors=errors,
        )

    async def async_step_name(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """User with a plain name (no HA person)."""
        errors: dict[str, str] = {}
        if user_input is not None:
            name = str(user_input.get(CONF_USER_NAME) or "").strip()
            taken = {f"name:{name.casefold()}"}
            if not name:
                errors["base"] = "name_required"
            elif any(
                s.unique_id in taken for s in self._get_entry().subentries.values()
            ):
                errors["base"] = "already_configured"
            else:
                return self._create_user(name, None)
        return self.async_show_form(
            step_id="name",
            data_schema=probatio.Schema(
                {probatio.Required(CONF_USER_NAME): TextSelector()}
            ),
            errors=errors,
        )

    def _create_user(self, name: str, person: str | None) -> SubentryFlowResult:
        return self.async_create_entry(
            title=name,
            unique_id=person or f"name:{name.casefold()}",
            data={
                CONF_KIND: KIND_PERSON if person else KIND_NAME,
                CONF_PERSON: person,
                CONF_USER_NAME: name,
                CONF_FINGERS: {},
            },
        )

    # -- manage ------------------------------------------------------

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Pick what to manage."""
        sub = self._get_reconfigure_subentry()
        if (reader := self._reader()) is not None and (
            device_id := reader.user_device_id(sub.subentry_id)
        ) is not None:
            dev_reg = dr.async_get(self.hass)
            device = dev_reg.async_get(device_id)
            if device is not None and device.disabled_by is not None:
                return self.async_abort(reason="device_disabled")
        return self.async_show_menu(
            step_id="reconfigure",
            menu_options=[
                "enroll_finger",
                "assign_slot",
                "remove_finger",
                # A person-linked user is named after the person: no renaming.
                *([] if self._is_person() else ["rename"]),
            ],
            description_placeholders=await self._placeholders(),
        )

    def _is_person(self) -> bool:
        return self._get_reconfigure_subentry().data.get(CONF_KIND) == KIND_PERSON

    def _fingers(self) -> dict[str, int]:
        return dict(self._get_reconfigure_subentry().data.get(CONF_FINGERS, {}))

    def _free_fingers(self) -> list[str]:
        """Fingers not enrolled yet: a finger can only be enrolled once."""
        enrolled = self._fingers()
        return [f for f in FINGERS if f not in enrolled]

    async def _marked_finger_selector(self) -> SelectSelector:
        """All fingers, the enrolled ones marked (options can't be disabled)."""
        enrolled = self._fingers()
        options = []
        for finger in FINGERS:
            label = await self._label(finger)
            if finger in enrolled:
                label = f"{label} ✓ #{enrolled[finger]}"
            options.append(SelectOptionDict(value=finger, label=label))
        return SelectSelector(
            SelectSelectorConfig(options=options, mode=SelectSelectorMode.DROPDOWN)
        )

    async def _abort_all_enrolled(self) -> SubentryFlowResult:
        return self.async_abort(
            reason="all_fingers_enrolled",
            description_placeholders=await self._placeholders(),
        )

    async def _label(self, finger: str) -> str:
        """Translated finger name ("Left thumb"), as in the finger selector."""
        if self._labels is None:
            prefix = f"component.{DOMAIN}.selector.finger.options."
            strings = await translation.async_get_translations(
                self.hass, self.hass.config.language, "selector", {DOMAIN}
            )
            self._labels = {
                k.removeprefix(prefix): v
                for k, v in strings.items()
                if k.startswith(prefix)
            }
        return self._labels.get(finger) or finger.replace("_", " ").capitalize()

    async def _placeholders(self, **extra: str) -> dict[str, str]:
        """Placeholders shared by every manage step: the user and their fingers."""
        fingers = self._fingers()
        text = ", ".join(
            [f"{await self._label(f)} (#{slot})" for f, slot in fingers.items()]
        )
        return {
            "user": self._get_reconfigure_subentry().title,
            "fingers": text or "none",
            **extra,
        }

    def _reader(self) -> Any:
        entry = self._get_entry()
        if entry.state is not ConfigEntryState.LOADED:
            return None
        return entry.runtime_data

    def _enroll_num_scans_supported(self) -> bool:
        """Return True when the ESP enroll service accepts num_scans."""
        params = self._get_entry().options.get(CONF_ACTION_PARAMS, {})
        allowed = params.get(ACTION_ENROLL)
        if allowed is None:
            return True  # unknown → show it (backward compat)
        return "num_scans" in allowed

    async def async_step_enroll_finger(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Choose the finger to enroll."""
        if self._reader() is None:
            return self.async_abort(reason="not_loaded")
        if not self._free_fingers():
            return await self._abort_all_enrolled()
        errors: dict[str, str] = {}
        num_scans_supported = self._enroll_num_scans_supported()
        if user_input is not None:
            self._finger = user_input["finger"]
            if num_scans_supported:
                self._num_scans = int(user_input["num_scans"])
            self._replace = self._finger in self._fingers()
            if self._replace:
                return await self.async_step_confirm_replace()
            return await self.async_step_enroll_progress()
        schema: dict[Any, Any] = {
            probatio.Required("finger"): await self._marked_finger_selector(),
        }
        if num_scans_supported:
            schema[probatio.Required("num_scans", default=2)] = NumberSelector(
                NumberSelectorConfig(min=1, max=6, mode=NumberSelectorMode.SLIDER)
            )
        return self.async_show_form(
            step_id="enroll_finger",
            data_schema=probatio.Schema(schema),
            errors=errors,
            description_placeholders=await self._placeholders(),
        )

    async def async_step_confirm_replace(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Confirm enrolling an enrolled finger again (replaces its print)."""
        if user_input is not None:
            return await self.async_step_enroll_progress()
        return self.async_show_form(
            step_id="confirm_replace",
            data_schema=probatio.Schema({}),
            description_placeholders=await self._placeholders(
                finger=await self._label(self._finger),
                slot=str(self._fingers()[self._finger]),
            ),
        )

    async def async_step_enroll_progress(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Wait for the reader while the user scans the finger."""
        reader = self._reader()
        if reader is None:
            return self.async_abort(reason="not_loaded")
        if self._task is None:
            num = self._num_scans
            self._task = self.hass.async_create_task(
                reader.async_enroll(
                    self._get_reconfigure_subentry().subentry_id,
                    self._finger,
                    num,
                    on_scan=lambda scans: self.async_update_progress(
                        min(scans / num, 1)
                    ),
                    replace=self._replace,
                )
            )
        if not self._task.done():
            return self.async_show_progress(
                step_id="enroll_progress",
                progress_action="enroll",
                description_placeholders=await self._placeholders(
                    num_scans=str(self._num_scans),
                    finger=await self._label(self._finger),
                ),
                progress_task=self._task,
            )
        try:
            self._slot = self._task.result()
        except HomeAssistantError as err:
            self._error = str(err)
            return self.async_show_progress_done(next_step_id="enroll_failed")
        finally:
            self._task = None
        return self.async_show_progress_done(next_step_id="enroll_done")

    async def async_step_enroll_done(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Enrollment succeeded."""
        return self.async_abort(
            reason="enrolled",
            description_placeholders=await self._placeholders(
                finger=await self._label(self._finger), slot=str(self._slot)
            ),
        )

    async def async_step_enroll_failed(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Enrollment failed."""
        return self.async_abort(
            reason="enroll_failed",
            description_placeholders=await self._placeholders(error=self._error),
        )

    async def async_step_assign_slot(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Map a slot already enrolled on the reader."""
        reader = self._reader()
        if reader is None:
            return self.async_abort(reason="not_loaded")
        if not self._free_fingers():
            return await self._abort_all_enrolled()
        errors: dict[str, str] = {}
        if user_input is not None:
            slot = int(user_input["slot"])
            if user_input["finger"] in self._fingers():
                errors["finger"] = "finger_enrolled"
            elif slot in reader.index:
                errors["slot"] = "slot_in_use"
            else:
                reader.async_assign(
                    self._get_reconfigure_subentry().subentry_id,
                    user_input["finger"],
                    slot,
                )
                return self.async_abort(
                    reason="assigned",
                    description_placeholders=await self._placeholders(
                        finger=await self._label(user_input["finger"]), slot=str(slot)
                    ),
                )
        return self.async_show_form(
            step_id="assign_slot",
            data_schema=probatio.Schema(
                {
                    probatio.Required("slot"): NumberSelector(
                        NumberSelectorConfig(
                            min=0, max=reader.capacity, mode=NumberSelectorMode.BOX
                        )
                    ),
                    probatio.Required("finger"): await self._marked_finger_selector(),
                }
            ),
            errors=errors,
            description_placeholders=await self._placeholders(),
        )

    async def async_step_remove_finger(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Remove a finger (also deleted on the reader)."""
        fingers = self._fingers()
        if not fingers:
            return self.async_abort(
                reason="no_fingers", description_placeholders=await self._placeholders()
            )
        if user_input is not None:
            fingers.pop(user_input["finger"], None)
            sub = self._get_reconfigure_subentry()
            return self.async_update_and_abort(
                self._get_entry(),
                sub,
                data_updates={CONF_FINGERS: fingers},
                reason="removed",
            )
        return self.async_show_form(
            step_id="remove_finger",
            data_schema=probatio.Schema(
                {probatio.Required("finger"): _finger_selector(list(fingers))}
            ),
            description_placeholders=await self._placeholders(),
        )

    async def async_step_rename(
        self, user_input: dict[str, Any] | None = None
    ) -> SubentryFlowResult:
        """Rename the user (plain-name users only)."""
        sub = self._get_reconfigure_subentry()
        if self._is_person():
            return self.async_abort(
                reason="rename_person",
                description_placeholders=await self._placeholders(),
            )
        if user_input is not None:
            name = user_input[CONF_USER_NAME].strip()
            return self.async_update_and_abort(
                self._get_entry(), sub, title=name, data_updates={CONF_USER_NAME: name}
            )
        return self.async_show_form(
            step_id="rename",
            data_schema=probatio.Schema(
                {probatio.Required(CONF_USER_NAME, default=sub.title): TextSelector()}
            ),
            description_placeholders=await self._placeholders(),
        )
