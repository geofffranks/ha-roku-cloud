"""Smoke test: package imports and constants exist."""
from custom_components.roku_cloud import const


def test_domain_constant():
    assert const.DOMAIN == "roku_cloud"
    assert const.DEVICES_URL.endswith("/account/api/v1/user/devices")
