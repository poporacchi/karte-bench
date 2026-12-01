import sys; sys.path.insert(0, ".")
import pytest
from bind_check import is_tailscale_ip, validate_bind_host


@pytest.mark.parametrize("ip", ["100.64.0.0", "100.64.0.1", "100.100.50.3", "100.127.255.255"])
def test_tailscale_true(ip):
    assert is_tailscale_ip(ip) is True


@pytest.mark.parametrize("ip", ["100.0.0.1", "100.63.255.255", "100.128.0.0", "100.200.1.1", "10.0.0.1", "abc", "", "100.64.0.1.5"])
def test_tailscale_false(ip):
    assert is_tailscale_ip(ip) is False


@pytest.mark.parametrize("host", ["localhost", "127.0.0.1", "127.0.0.2", "::1", "100.64.0.1", "100.127.1.1"])
def test_validate_ok(host):
    assert validate_bind_host(host) == host


@pytest.mark.parametrize("host", ["0.0.0.0", "::", "192.168.1.10", "100.0.0.1", "100.128.0.1", "example.com", "", "100.64.0.1.5"])
def test_validate_reject(host):
    with pytest.raises(ValueError):
        validate_bind_host(host)
