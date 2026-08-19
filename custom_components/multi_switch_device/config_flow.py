from __future__ import annotations

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import CONF_ENTITIES, CONF_NAME, DEFAULT_NAME, DOMAIN


def entities_selector():
    return selector.EntitySelector(
        selector.EntitySelectorConfig(domain="switch", multiple=True)
    )


class MultiSwitchDeviceConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            entities = list(dict.fromkeys(user_input[CONF_ENTITIES]))
            if not entities:
                errors["base"] = "no_entities"
            else:
                return self.async_create_entry(
                    title=user_input[CONF_NAME],
                    data={
                        CONF_NAME: user_input[CONF_NAME],
                        CONF_ENTITIES: entities,
                    },
                )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema({
                vol.Required(CONF_NAME, default=DEFAULT_NAME): str,
                vol.Required(CONF_ENTITIES): entities_selector(),
            }),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return MultiSwitchOptionsFlow(config_entry)


class MultiSwitchOptionsFlow(config_entries.OptionsFlow):
    def __init__(self, config_entry):
        self._config_entry = config_entry

    async def async_step_init(self, user_input=None):
        errors = {}
        current_name = self._config_entry.options.get(
            CONF_NAME, self._config_entry.data[CONF_NAME]
        )
        current_entities = self._config_entry.options.get(
            CONF_ENTITIES, self._config_entry.data[CONF_ENTITIES]
        )

        if user_input is not None:
            entities = list(dict.fromkeys(user_input[CONF_ENTITIES]))
            if not entities:
                errors["base"] = "no_entities"
            else:
                return self.async_create_entry(
                    title="",
                    data={
                        CONF_NAME: user_input[CONF_NAME],
                        CONF_ENTITIES: entities,
                    },
                )

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({
                vol.Required(CONF_NAME, default=current_name): str,
                vol.Required(CONF_ENTITIES, default=current_entities): entities_selector(),
            }),
            errors=errors,
        )
