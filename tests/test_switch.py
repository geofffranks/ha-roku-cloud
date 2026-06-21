"""Tests for the Roku Cloud guest-mode switch."""
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from homeassistant.exceptions import HomeAssistantError

from custom_components.roku_cloud.switch import RokuGuestModeSwitch


def _coord(data, success=True, client=None):
    return SimpleNamespace(
        data=data,
        last_update_success=success,
        client=client or AsyncMock(),
        async_request_refresh=AsyncMock(),
    )


_DATA = {"ESN1": {"id": "i1", "name": "Lake TV", "model": "TCL",
                  "location": "Lake House", "guest_mode": False}}


def test_is_on_reflects_guest_mode():
    ent = RokuGuestModeSwitch(_coord({"ESN1": {**_DATA["ESN1"], "guest_mode": True}}), "ESN1")
    assert ent.is_on is True
    assert ent.unique_id == "ESN1_guest_mode"


def test_available_not_gated_on_pin():
    ent = RokuGuestModeSwitch(_coord(_DATA), "ESN1")
    assert ent.available is True


def test_unavailable_when_update_failed():
    ent = RokuGuestModeSwitch(_coord(_DATA, success=False), "ESN1")
    assert ent.available is False


async def test_turn_on_calls_client_with_device_id():
    coord = _coord(_DATA)
    ent = RokuGuestModeSwitch(coord, "ESN1")
    await ent.async_turn_on()
    coord.client.async_set_guest_mode.assert_awaited_once_with("i1", True)
    coord.async_request_refresh.assert_awaited_once()


async def test_turn_off_sends_false():
    coord = _coord({"ESN1": {**_DATA["ESN1"], "guest_mode": True}})
    ent = RokuGuestModeSwitch(coord, "ESN1")
    await ent.async_turn_off()
    coord.client.async_set_guest_mode.assert_awaited_once_with("i1", False)


async def test_turn_on_wraps_client_error():
    from custom_components.roku_cloud.client import RokuCloudApiError
    coord = _coord(_DATA)
    coord.client.async_set_guest_mode.side_effect = RokuCloudApiError("no PIN configured")
    ent = RokuGuestModeSwitch(coord, "ESN1")
    with pytest.raises(HomeAssistantError):
        await ent.async_turn_on()


async def test_turn_on_auth_error_triggers_reauth():
    from homeassistant.exceptions import ConfigEntryAuthFailed

    from custom_components.roku_cloud.client import RokuCloudAuthError
    coord = _coord(_DATA)
    coord.client.async_set_guest_mode.side_effect = RokuCloudAuthError("401")
    ent = RokuGuestModeSwitch(coord, "ESN1")
    with pytest.raises(ConfigEntryAuthFailed):
        await ent.async_turn_on()


async def test_turn_on_no_device_id_raises():
    coord = _coord({"ESN1": {**_DATA["ESN1"], "id": None}})
    ent = RokuGuestModeSwitch(coord, "ESN1")
    with pytest.raises(HomeAssistantError):
        await ent.async_turn_on()
    coord.client.async_set_guest_mode.assert_not_awaited()
