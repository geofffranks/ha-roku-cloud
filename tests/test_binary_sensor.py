"""Tests for the Roku Cloud guest-mode binary sensor."""
from types import SimpleNamespace

from custom_components.roku_cloud.binary_sensor import RokuGuestModeBinarySensor


def _coord(data, success=True):
    return SimpleNamespace(data=data, last_update_success=success)


def test_is_on_reflects_guest_mode():
    coord = _coord({"ESN1": {"name": "Lake TV", "model": "TCL",
                             "location": "Lake House", "guest_mode": True}})
    ent = RokuGuestModeBinarySensor(coord, "ESN1")
    assert ent.is_on is True
    assert ent.unique_id == "ESN1_guest_mode"


def test_off_when_guest_mode_false():
    coord = _coord({"ESN1": {"name": "x", "model": "y",
                             "location": "z", "guest_mode": False}})
    ent = RokuGuestModeBinarySensor(coord, "ESN1")
    assert ent.is_on is False


def test_unavailable_when_device_missing():
    coord = _coord({}, success=True)
    ent = RokuGuestModeBinarySensor(coord, "ESN1")
    assert ent.available is False


def test_unavailable_when_update_failed():
    coord = _coord({"ESN1": {"name": "x", "model": "y",
                             "location": "z", "guest_mode": True}}, success=False)
    ent = RokuGuestModeBinarySensor(coord, "ESN1")
    assert ent.available is False


def test_device_info_keyed_by_esn():
    coord = _coord({"ESN1": {"name": "Lake TV", "model": "TCL",
                             "location": "Lake House", "guest_mode": True}})
    ent = RokuGuestModeBinarySensor(coord, "ESN1")
    info = ent.device_info
    assert ("roku_cloud", "ESN1") in info["identifiers"]
    assert info["name"] == "Lake TV"
