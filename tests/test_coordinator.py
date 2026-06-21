"""Tests for RokuCloudCoordinator."""
from unittest.mock import AsyncMock

import pytest
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import UpdateFailed
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.roku_cloud.client import RokuCloudApiError, RokuCloudAuthError
from custom_components.roku_cloud.const import DOMAIN
from custom_components.roku_cloud.coordinator import RokuCloudCoordinator

_DEVICES = [
    {"id": "i1", "esn": "ESN1", "name": "Lake TV", "location": "Lake House",
     "modelName": "TCL", "guestModeEnabled": True},
    {"id": "i2", "esn": "ESN2", "name": "Office", "location": "Office",
     "modelName": "Stick", "guestModeEnabled": False},
    {"id": "i3", "name": "NoEsn", "guestModeEnabled": True},  # dropped: no esn
]


def _make(hass, client):
    entry = MockConfigEntry(domain=DOMAIN, data={})
    entry.add_to_hass(hass)
    return RokuCloudCoordinator(hass, entry, client, scan_interval_min=30)


async def test_update_transforms_devices(hass):
    client = AsyncMock()
    client.async_get_devices.return_value = _DEVICES
    coord = _make(hass, client)
    data = await coord._async_update_data()
    assert set(data) == {"ESN1", "ESN2"}
    assert data["ESN1"]["guest_mode"] is True
    assert data["ESN2"]["guest_mode"] is False
    assert data["ESN1"]["location"] == "Lake House"
    assert data["ESN1"]["model"] == "TCL"
    assert data["ESN1"]["id"] == "i1"


async def test_absent_guest_mode_field_is_none(hass):
    client = AsyncMock()
    client.async_get_devices.return_value = [
        {"id": "i9", "esn": "ESN9", "name": "Mystery", "modelName": "X"},
    ]
    coord = _make(hass, client)
    data = await coord._async_update_data()
    # Missing guestModeEnabled -> None (unknown), not a false False.
    assert data["ESN9"]["guest_mode"] is None


async def test_auth_error_raises_config_entry_auth_failed(hass):
    client = AsyncMock()
    client.async_get_devices.side_effect = RokuCloudAuthError("expired")
    coord = _make(hass, client)
    with pytest.raises(ConfigEntryAuthFailed):
        await coord._async_update_data()


async def test_api_error_raises_update_failed(hass):
    client = AsyncMock()
    client.async_get_devices.side_effect = RokuCloudApiError("boom")
    coord = _make(hass, client)
    with pytest.raises(UpdateFailed):
        await coord._async_update_data()


async def test_coordinator_exposes_client(hass):
    client = AsyncMock()
    coord = _make(hass, client)
    assert coord.client is client
