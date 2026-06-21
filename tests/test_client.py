"""Tests for RokuCloudClient."""
import asyncio

import aiohttp
import pytest
from aioresponses import aioresponses

from custom_components.roku_cloud.client import (
    RokuCloudApiError,
    RokuCloudAuthError,
    RokuCloudClient,
    parse_cookie_header,
)
from custom_components.roku_cloud.const import DEVICES_URL

_OK_BODY = {
    "userId": "u1",
    "streamingDevices": [
        {"id": "i1", "esn": "ESN1", "name": "Lake TV",
         "location": "Lake House", "modelName": "TCL", "guestModeEnabled": True},
    ],
    "smartHomeDevices": [],
}


def test_parse_cookie_header():
    jar = parse_cookie_header("a=1; b=two; ks.session=xyz")
    assert jar == {"a": "1", "b": "two", "ks.session": "xyz"}


def test_parse_cookie_header_skips_malformed():
    jar = parse_cookie_header("  ; novalue ; k=v ;")
    assert jar == {"k": "v"}


async def _client():
    session = aiohttp.ClientSession()
    return session, RokuCloudClient(session, "ks.session=xyz")


async def test_get_devices_ok():
    session, client = await _client()
    with aioresponses() as m:
        m.get(DEVICES_URL, status=200, payload=_OK_BODY)
        devices = await client.async_get_devices()
    await session.close()
    assert devices[0]["esn"] == "ESN1"
    assert devices[0]["guestModeEnabled"] is True


async def test_get_devices_403_is_auth_error():
    session, client = await _client()
    with aioresponses() as m:
        m.get(DEVICES_URL, status=403, body="forbidden")
        with pytest.raises(RokuCloudAuthError):
            await client.async_get_devices()
    await session.close()


async def test_get_devices_redirect_is_auth_error():
    session, client = await _client()
    with aioresponses() as m:
        m.get(DEVICES_URL, status=302, headers={"Location": "https://my.roku.com/signin"})
        with pytest.raises(RokuCloudAuthError):
            await client.async_get_devices()
    await session.close()


async def test_get_devices_html_body_is_auth_error():
    session, client = await _client()
    with aioresponses() as m:
        m.get(DEVICES_URL, status=200, body="<html>login</html>",
              content_type="text/html")
        with pytest.raises(RokuCloudAuthError):
            await client.async_get_devices()
    await session.close()


async def test_get_devices_500_is_api_error():
    session, client = await _client()
    with aioresponses() as m:
        m.get(DEVICES_URL, status=503, body="busy")
        with pytest.raises(RokuCloudApiError):
            await client.async_get_devices()
    await session.close()


async def test_get_devices_timeout_is_api_error():
    session, client = await _client()
    with aioresponses() as m:
        m.get(DEVICES_URL, exception=asyncio.TimeoutError())
        with pytest.raises(RokuCloudApiError):
            await client.async_get_devices()
    await session.close()


async def test_get_devices_non_list_is_api_error():
    session, client = await _client()
    with aioresponses() as m:
        m.get(DEVICES_URL, status=200, payload={"streamingDevices": None})
        with pytest.raises(RokuCloudApiError):
            await client.async_get_devices()
    await session.close()


async def test_get_devices_missing_key_is_api_error():
    session, client = await _client()
    with aioresponses() as m:
        m.get(DEVICES_URL, status=200, payload={"userId": "u1"})
        with pytest.raises(RokuCloudApiError):
            await client.async_get_devices()
    await session.close()


from custom_components.roku_cloud.const import GUEST_MODE_URL


def _client_with_pin(pin):
    import aiohttp
    session = aiohttp.ClientSession()
    return session, RokuCloudClient(session, "ks.session=xyz", pin)


async def test_set_guest_mode_on_builds_put():
    session, client = _client_with_pin("1234")
    with aioresponses() as m:
        m.put(f"{GUEST_MODE_URL}/DEV1", status=200)
        await client.async_set_guest_mode("DEV1", True)
        req = m.requests[("PUT", __import__("yarl").URL(f"{GUEST_MODE_URL}/DEV1"))][0]
        assert req.kwargs["cookies"] == {"ks.session": "xyz"}
        assert req.kwargs["json"] == {"pinCode": "1234", "guestMode": "ON"}
        assert req.kwargs["allow_redirects"] is False
    await session.close()


async def test_set_guest_mode_off_sends_off():
    session, client = _client_with_pin("1234")
    with aioresponses() as m:
        m.put(f"{GUEST_MODE_URL}/DEV1", status=204)
        await client.async_set_guest_mode("DEV1", False)
        req = m.requests[("PUT", __import__("yarl").URL(f"{GUEST_MODE_URL}/DEV1"))][0]
        assert req.kwargs["json"]["guestMode"] == "OFF"
    await session.close()


async def test_set_guest_mode_no_pin_is_api_error():
    session, client = _client_with_pin(None)
    with pytest.raises(RokuCloudApiError):
        await client.async_set_guest_mode("DEV1", True)
    await session.close()


async def test_set_guest_mode_403_is_auth_error():
    session, client = _client_with_pin("1234")
    with aioresponses() as m:
        m.put(f"{GUEST_MODE_URL}/DEV1", status=403)
        with pytest.raises(RokuCloudAuthError):
            await client.async_set_guest_mode("DEV1", True)
    await session.close()


async def test_set_guest_mode_400_is_api_error():
    session, client = _client_with_pin("9999")
    with aioresponses() as m:
        m.put(f"{GUEST_MODE_URL}/DEV1", status=400)
        with pytest.raises(RokuCloudApiError):
            await client.async_set_guest_mode("DEV1", True)
    await session.close()
