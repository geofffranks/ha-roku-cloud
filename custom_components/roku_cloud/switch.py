"""Guest-mode switches for the Roku Cloud integration."""
from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .client import RokuCloudApiError, RokuCloudAuthError
from .const import DOMAIN
from .coordinator import RokuCloudCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up guest-mode switches, adding new devices as they appear."""
    coordinator: RokuCloudCoordinator = entry.runtime_data
    known: set[str] = set()

    @callback
    def _add_new() -> None:
        if coordinator.data is None:
            return
        new = [esn for esn in coordinator.data if esn not in known]
        if not new:
            return
        known.update(new)
        async_add_entities(RokuGuestModeSwitch(coordinator, esn) for esn in new)

    _add_new()
    entry.async_on_unload(coordinator.async_add_listener(_add_new))


class RokuGuestModeSwitch(
    CoordinatorEntity[RokuCloudCoordinator], SwitchEntity
):
    """A device's guest-mode flag, settable via the account PIN."""

    _attr_has_entity_name = True
    _attr_name = "Guest mode"

    def __init__(self, coordinator: RokuCloudCoordinator, esn: str) -> None:
        super().__init__(coordinator)
        self._esn = esn
        self._attr_unique_id = f"{esn}_guest_mode"

    @property
    def _device(self) -> dict | None:
        if self.coordinator.data is None:
            return None
        return self.coordinator.data.get(self._esn)

    @property
    def device_info(self) -> DeviceInfo:
        device = self._device or {}
        return DeviceInfo(
            identifiers={(DOMAIN, self._esn)},
            manufacturer="Roku",
            name=device.get("name"),
            model=device.get("model"),
        )

    @property
    def available(self) -> bool:
        # Reading state needs no PIN; only writing does. Don't gate on PIN.
        return super().available and self._device is not None

    @property
    def is_on(self) -> bool | None:
        device = self._device
        return None if device is None else device.get("guest_mode")

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self._set(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self._set(False)

    async def _set(self, on: bool) -> None:
        device = self._device
        if device is None:
            raise HomeAssistantError("Roku device is not available")
        device_id = device.get("id")
        if not device_id:
            raise HomeAssistantError("Roku device has no id; cannot set guest mode")
        try:
            await self.coordinator.client.async_set_guest_mode(device_id, on)
        except RokuCloudAuthError as err:
            # Expired session -> trigger HA's reauth flow, not a dead-end toast.
            raise ConfigEntryAuthFailed("Roku session expired") from err
        except RokuCloudApiError as err:
            raise HomeAssistantError(f"Failed to set guest mode: {err}") from err
        await self.coordinator.async_request_refresh()
