"""Tests for the Roku Cloud config + options + reauth flows."""
from unittest.mock import patch

from homeassistant.config_entries import SOURCE_USER
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.roku_cloud.client import RokuCloudApiError, RokuCloudAuthError
from custom_components.roku_cloud.const import (
    CONF_COOKIE_HEADER,
    CONF_PIN_CODE,
    CONF_SCAN_INTERVAL,
    DOMAIN,
)

_VALIDATE = "custom_components.roku_cloud.config_flow._validate"


async def test_user_flow_success(hass, enable_custom_integrations):
    with patch(_VALIDATE, return_value=None):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_COOKIE_HEADER: "ks.session=xyz", CONF_PIN_CODE: "1234"}
        )
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_COOKIE_HEADER] == "ks.session=xyz"


async def test_user_flow_invalid_auth(hass, enable_custom_integrations):
    with patch(_VALIDATE, side_effect=RokuCloudAuthError()):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_COOKIE_HEADER: "bad", CONF_PIN_CODE: "1234"}
        )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_auth"}


async def test_user_flow_cannot_connect(hass, enable_custom_integrations):
    with patch(_VALIDATE, side_effect=RokuCloudApiError()):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_COOKIE_HEADER: "x", CONF_PIN_CODE: "1234"}
        )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect"}


async def test_reauth_updates_cookie(hass, enable_custom_integrations):
    entry = MockConfigEntry(
        domain=DOMAIN, data={CONF_COOKIE_HEADER: "old"}, unique_id=DOMAIN
    )
    entry.add_to_hass(hass)
    result = await entry.start_reauth_flow(hass)
    with patch(_VALIDATE, return_value=None):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_COOKIE_HEADER: "new"}
        )
    assert result["type"] == FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data[CONF_COOKIE_HEADER] == "new"


async def test_user_flow_requires_pin(hass, enable_custom_integrations):
    from unittest.mock import patch
    from homeassistant.config_entries import SOURCE_USER
    from homeassistant.data_entry_flow import FlowResultType
    with patch(_VALIDATE, return_value=None):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_COOKIE_HEADER: "ks.session=xyz", CONF_PIN_CODE: "1234"},
        )
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_PIN_CODE] == "1234"


async def test_user_flow_rejects_bad_pin(hass, enable_custom_integrations):
    from unittest.mock import patch
    from homeassistant.config_entries import SOURCE_USER
    from homeassistant.data_entry_flow import FlowResultType
    with patch(_VALIDATE, return_value=None):
        result = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": SOURCE_USER}
        )
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"],
            {CONF_COOKIE_HEADER: "ks.session=xyz", CONF_PIN_CODE: "12"},
        )
    assert result["type"] == FlowResultType.FORM
    assert result["errors"] == {"base": "invalid_pin"}


async def test_reconfigure_adds_pin(hass, enable_custom_integrations):
    from unittest.mock import patch
    from homeassistant.data_entry_flow import FlowResultType
    entry = MockConfigEntry(
        domain=DOMAIN, data={CONF_COOKIE_HEADER: "ks.session=xyz"}, unique_id=DOMAIN
    )
    entry.add_to_hass(hass)
    result = await entry.start_reconfigure_flow(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_PIN_CODE: "4321"}
    )
    assert result["type"] == FlowResultType.ABORT
    assert result["reason"] == "reconfigure_successful"
    assert entry.data[CONF_PIN_CODE] == "4321"
    assert entry.data[CONF_COOKIE_HEADER] == "ks.session=xyz"


async def test_options_flow_sets_scan_interval(hass, enable_custom_integrations):
    entry = MockConfigEntry(
        domain=DOMAIN, data={CONF_COOKIE_HEADER: "x"}, unique_id=DOMAIN
    )
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_SCAN_INTERVAL: 15}
    )
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_SCAN_INTERVAL] == 15
