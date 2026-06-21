"""Config, reauth, and options flows for Roku Cloud."""
from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .client import RokuCloudApiError, RokuCloudAuthError, RokuCloudClient
from .const import (
    CONF_COOKIE_HEADER,
    CONF_PIN_CODE,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL_MIN,
    DOMAIN,
    MIN_SCAN_INTERVAL_MIN,
)

_COOKIE_SCHEMA = vol.Schema({vol.Required(CONF_COOKIE_HEADER): str})
_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_COOKIE_HEADER): str,
        vol.Required(CONF_PIN_CODE): str,
    }
)
_PIN_SCHEMA = vol.Schema({vol.Required(CONF_PIN_CODE): str})


def _is_four_digits(value: str) -> bool:
    # isascii() rejects non-ASCII decimal digits (e.g. Arabic-Indic) the API won't accept.
    return isinstance(value, str) and value.isascii() and value.isdigit() and len(value) == 4


async def _validate(hass: HomeAssistant, cookie_header: str) -> None:
    """Raise RokuCloudAuthError / RokuCloudApiError if the cookie is no good."""
    session = async_get_clientsession(hass)
    client = RokuCloudClient(session, cookie_header)
    await client.async_get_devices()


class RokuCloudConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle the initial setup and reauth."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            if not _is_four_digits(user_input[CONF_PIN_CODE]):
                errors["base"] = "invalid_pin"
            else:
                # Single-account: abort before the network round-trip if set up.
                await self.async_set_unique_id(DOMAIN)
                self._abort_if_unique_id_configured()
                try:
                    await _validate(self.hass, user_input[CONF_COOKIE_HEADER])
                except RokuCloudAuthError:
                    errors["base"] = "invalid_auth"
                except RokuCloudApiError:
                    errors["base"] = "cannot_connect"
                else:
                    return self.async_create_entry(title="Roku Cloud", data=user_input)
        return self.async_show_form(
            step_id="user", data_schema=_USER_SCHEMA, errors=errors
        )

    async def async_step_reauth(
        self, entry_data: dict[str, Any]
    ) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                await _validate(self.hass, user_input[CONF_COOKIE_HEADER])
            except RokuCloudAuthError:
                errors["base"] = "invalid_auth"
            except RokuCloudApiError:
                errors["base"] = "cannot_connect"
            else:
                reauth_entry = self._get_reauth_entry()
                # Merge so any other entry.data keys survive a cookie-only reauth.
                return self.async_update_reload_and_abort(
                    reauth_entry, data={**reauth_entry.data, **user_input}
                )
        return self.async_show_form(
            step_id="reauth_confirm", data_schema=_COOKIE_SCHEMA, errors=errors
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            if not _is_four_digits(user_input[CONF_PIN_CODE]):
                errors["base"] = "invalid_pin"
            else:
                entry = self._get_reconfigure_entry()
                return self.async_update_reload_and_abort(
                    entry, data={**entry.data, **user_input}
                )
        return self.async_show_form(
            step_id="reconfigure", data_schema=_PIN_SCHEMA, errors=errors
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry) -> OptionsFlow:
        return RokuCloudOptionsFlow()


class RokuCloudOptionsFlow(OptionsFlow):
    """Adjust the poll interval."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)
        current = self.config_entry.options.get(
            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_MIN
        )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_SCAN_INTERVAL,
                        # suggested_value prefills without locking (OptionsFlow rule)
                        description={"suggested_value": current},
                    ): vol.All(int, vol.Range(min=MIN_SCAN_INTERVAL_MIN)),
                }
            ),
        )
