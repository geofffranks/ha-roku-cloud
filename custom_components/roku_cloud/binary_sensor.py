"""Guest-mode binary sensors for the Roku Cloud integration."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import RokuCloudCoordinator


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up guest-mode sensors, adding new devices as they appear."""
    coordinator: RokuCloudCoordinator = entry.runtime_data
    known: set[str] = set()

    @callback
    def _add_new() -> None:
        if coordinator.data is None:  # a poll failed before any successful fetch
            return
        new = [esn for esn in coordinator.data if esn not in known]
        if not new:
            return
        known.update(new)
        async_add_entities(
            RokuGuestModeBinarySensor(coordinator, esn) for esn in new
        )

    _add_new()
    entry.async_on_unload(coordinator.async_add_listener(_add_new))


class RokuGuestModeBinarySensor(
    CoordinatorEntity[RokuCloudCoordinator], BinarySensorEntity
):
    """Reflects a single Roku device's guestModeEnabled flag."""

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
        # Unavailable on fetch failure OR if this esn dropped from the account
        # response — drives the Phase 2 "couldn't verify" alert.
        return super().available and self._device is not None

    @property
    def is_on(self) -> bool | None:
        device = self._device
        return None if device is None else device.get("guest_mode")
