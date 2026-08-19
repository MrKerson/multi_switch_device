from __future__ import annotations

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import STATE_ON
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers import entity_registry as er

from .const import CONF_ENTITIES, CONF_NAME, DOMAIN


def entry_value(entry: ConfigEntry, key: str):
    return entry.options.get(key, entry.data[key])


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    device_name = entry_value(entry, CONF_NAME)
    source_entities = list(entry_value(entry, CONF_ENTITIES))

    expected = {
        f"{entry.entry_id}:{source_entity_id}"
        for source_entity_id in source_entities
    }

    registry = er.async_get(hass)
    for reg_entry in list(registry.entities.values()):
        if (
            reg_entry.config_entry_id == entry.entry_id
            and reg_entry.platform == DOMAIN
            and reg_entry.domain == "switch"
            and reg_entry.unique_id not in expected
        ):
            registry.async_remove(reg_entry.entity_id)

    async_add_entities(
        MultiSwitchProxy(entry, device_name, entity_id)
        for entity_id in source_entities
    )


class MultiSwitchProxy(SwitchEntity):
    _attr_should_poll = False
    _attr_has_entity_name = True

    def __init__(self, entry, device_name, source_entity_id):
        self._source_entity_id = source_entity_id
        self._attr_unique_id = f"{entry.entry_id}:{source_entity_id}"

        # Important: the virtual entity must not get the same entity_id as
        # the source switch. Otherwise Home Assistant creates the device
        # but rejects the proxy entity because its entity_id already exists.
        source_object_id = source_entity_id.split(".", 1)[1]
        safe_object_id = "".join(
            ch if ch.isalnum() or ch == "_" else "_"
            for ch in source_object_id.lower()
        )
        self.entity_id = (
            f"switch.multi_switch_{safe_object_id}"
        )

        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=device_name,
            manufacturer="Home Assistant",
            model="Virtual Multi Switch",
        )

    @property
    def name(self):
        state = self.hass.states.get(self._source_entity_id)
        if state is not None:
            return state.attributes.get("friendly_name", self._source_entity_id)
        return self._source_entity_id

    @property
    def is_on(self):
        return self.hass.states.is_state(self._source_entity_id, STATE_ON)

    @property
    def available(self):
        state = self.hass.states.get(self._source_entity_id)
        return state is not None and state.state not in ("unavailable", "unknown")

    @property
    def extra_state_attributes(self):
        return {"source_entity_id": self._source_entity_id}

    async def async_turn_on(self, **kwargs):
        await self.hass.services.async_call(
            "switch", "turn_on",
            {"entity_id": self._source_entity_id},
            blocking=True,
        )

    async def async_turn_off(self, **kwargs):
        await self.hass.services.async_call(
            "switch", "turn_off",
            {"entity_id": self._source_entity_id},
            blocking=True,
        )

    async def async_added_to_hass(self):
        @callback
        def source_changed(event: Event):
            self.async_write_ha_state()

        self.async_on_remove(
            async_track_state_change_event(
                self.hass,
                [self._source_entity_id],
                source_changed,
            )
        )
