"""HTTP client for the my.roku.com account API."""
from __future__ import annotations

import asyncio

import aiohttp

from .const import DEVICES_URL, GUEST_MODE_URL

_REDIRECT_STATUSES = (301, 302, 303, 307, 308)


class RokuCloudAuthError(Exception):
    """Session cookie is invalid or expired."""


class RokuCloudApiError(Exception):
    """Transient API or network error."""


def parse_cookie_header(cookie_header: str) -> dict[str, str]:
    """Parse a raw 'k=v; k2=v2' Cookie header into a name->value dict."""
    jar: dict[str, str] = {}
    for part in cookie_header.split(";"):
        part = part.strip()
        if not part or "=" not in part:
            continue
        name, _, value = part.partition("=")
        name = name.strip()
        if name:
            jar[name] = value.strip()
    return jar


class RokuCloudClient:
    """Fetches device guest-mode state from the my.roku.com account API."""

    def __init__(
        self, session: aiohttp.ClientSession, cookie_header: str, pin_code: str | None = None
    ) -> None:
        self._session = session
        self._cookies = parse_cookie_header(cookie_header)
        self._pin = pin_code

    async def async_get_devices(self) -> list[dict]:
        """Return the streamingDevices list, or raise auth/api error."""
        try:
            # allow_redirects=False so an expired session (which redirects to
            # /signin) is detected as auth failure, not silently followed.
            # async with releases the connection on every exit path, including
            # the error raises below.
            async with self._session.get(
                DEVICES_URL,
                cookies=self._cookies,
                headers={"Accept": "application/json"},
                allow_redirects=False,
            ) as resp:
                if resp.status in _REDIRECT_STATUSES:
                    raise RokuCloudAuthError("redirected to signin")
                if resp.status in (401, 403):
                    raise RokuCloudAuthError(f"auth status {resp.status}")
                if resp.status >= 500:
                    raise RokuCloudApiError(f"server status {resp.status}")
                if resp.status != 200:
                    raise RokuCloudApiError(f"unexpected status {resp.status}")
                try:
                    # content_type=None: tolerate non-standard JSON content types.
                    data = await resp.json(content_type=None)
                except ValueError as err:
                    # non-JSON body (e.g. HTML signin page) -> expired session.
                    raise RokuCloudAuthError(
                        "non-JSON body (likely signin page)"
                    ) from err
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            # Failure issuing the request OR streaming the body
            # (e.g. ClientPayloadError on a truncated response) -> transient.
            raise RokuCloudApiError(str(err)) from err

        # A valid-JSON 200 that lacks the expected field is an API/schema problem,
        # not an expired session (auth expiry shows up as redirect/401/403/HTML
        # above). Classify as transient so HA retries instead of nagging reauth.
        if not isinstance(data, dict) or not isinstance(
            data.get("streamingDevices"), list
        ):
            raise RokuCloudApiError("response missing streamingDevices list")
        return data["streamingDevices"]

    async def async_set_guest_mode(self, device_id: str, on: bool) -> None:
        """Set a device's guest mode ON/OFF via the account PIN."""
        if not self._pin:
            # No PIN stored -> caller must run Reconfigure. Message carries no secret.
            raise RokuCloudApiError("no PIN configured; run Reconfigure")
        body = {"pinCode": self._pin, "guestMode": "ON" if on else "OFF"}
        try:
            async with self._session.put(
                f"{GUEST_MODE_URL}/{device_id}",
                cookies=self._cookies,
                json=body,
                allow_redirects=False,
            ) as resp:
                if resp.status in _REDIRECT_STATUSES:
                    raise RokuCloudAuthError("redirected to signin")
                if resp.status in (401, 403):
                    raise RokuCloudAuthError(f"auth status {resp.status}")
                if resp.status >= 500:
                    raise RokuCloudApiError(f"server status {resp.status}")
                if resp.status not in (200, 204):
                    # includes 400 (e.g. wrong PIN) -> transient/user error, not auth.
                    raise RokuCloudApiError(f"set guest mode failed: {resp.status}")
        except (aiohttp.ClientError, asyncio.TimeoutError) as err:
            raise RokuCloudApiError(str(err)) from err
