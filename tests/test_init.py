"""Setup/unload tests for roku_cloud."""
from unittest.mock import AsyncMock, patch

from homeassistant.config_entries import ConfigEntryState
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.roku_cloud.const import CONF_COOKIE_HEADER, DOMAIN

_DEVICES = [
    {"id": "i1", "esn": "ESN1", "name": "Lake TV", "location": "Lake House",
     "modelName": "TCL", "guestModeEnabled": True},
]


async def test_setup_and_unload(hass, enable_custom_integrations):
    entry = MockConfigEntry(
        domain=DOMAIN, data={CONF_COOKIE_HEADER: "ks.session=xyz"}, unique_id=DOMAIN
    )
    entry.add_to_hass(hass)
    with patch(
        "custom_components.roku_cloud.RokuCloudClient.async_get_devices",
        new=AsyncMock(return_value=_DEVICES),
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get("binary_sensor.lake_tv_guest_mode") is not None

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.NOT_LOADED
