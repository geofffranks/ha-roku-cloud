"""The Roku Cloud integration."""
from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .client import RokuCloudClient
from .const import CONF_COOKIE_HEADER, CONF_PIN_CODE, CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_MIN
from .coordinator import RokuCloudCoordinator

PLATFORMS: list[Platform] = [Platform.SWITCH]

type RokuCloudConfigEntry = ConfigEntry[RokuCloudCoordinator]


async def async_setup_entry(
    hass: HomeAssistant, entry: RokuCloudConfigEntry
) -> bool:
    session = async_get_clientsession(hass)
    client = RokuCloudClient(
        session,
        entry.data[CONF_COOKIE_HEADER],
        entry.data.get(CONF_PIN_CODE),
    )
    scan = entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_MIN)
    coordinator = RokuCloudCoordinator(hass, entry, client, scan)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_reload_entry))
    return True


async def _async_reload_entry(
    hass: HomeAssistant, entry: RokuCloudConfigEntry
) -> None:
    # Delegate to HA's reload so bookkeeping (listeners, platforms) is correct.
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(
    hass: HomeAssistant, entry: RokuCloudConfigEntry
) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
