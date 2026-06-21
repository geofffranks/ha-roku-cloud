"""DataUpdateCoordinator for the Roku Cloud integration."""
from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .client import RokuCloudApiError, RokuCloudAuthError, RokuCloudClient
from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


class RokuCloudCoordinator(DataUpdateCoordinator[dict[str, dict]]):
    """Polls the account API and exposes per-esn guest-mode state."""

    client: RokuCloudClient

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        client: RokuCloudClient,
        scan_interval_min: int,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(minutes=scan_interval_min),
        )
        self.client = client

    async def _async_update_data(self) -> dict[str, dict]:
        try:
            devices = await self.client.async_get_devices()
        except RokuCloudAuthError as err:
            # ConfigEntryAuthFailed triggers HA's reauth flow (re-paste cookie).
            raise ConfigEntryAuthFailed(str(err)) from err
        except RokuCloudApiError as err:
            raise UpdateFailed(str(err)) from err

        return {
            device["esn"]: {
                "id": device.get("id"),
                "name": device.get("name"),
                "location": device.get("location"),
                "model": device.get("modelName"),
                # Preserve None when the field is absent so it surfaces as
                # "unknown" (couldn't verify), not a false "off".
                "guest_mode": (
                    None
                    if device.get("guestModeEnabled") is None
                    else bool(device["guestModeEnabled"])
                ),
            }
            for device in devices
            if device.get("esn")  # esn is the stable key; skip entries without it
        }
