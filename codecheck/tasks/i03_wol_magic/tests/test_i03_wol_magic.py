import sys; sys.path.insert(0, ".")
import pytest
from wol import parse_mac, format_mac, magic_packet

MAC = bytes.fromhex("aabbccddeeff")


@pytest.mark.parametrize("s", [
    "AA:BB:CC:DD:EE:FF", "aa:bb:cc:dd:ee:ff", "aa-bb-cc-dd-ee-ff",
    "aabb.ccdd.eeff", "AABBCCDDEEFF", "  aa:bb:cc:dd:ee:ff\n",
])
def test_parse_variants(s):
    assert parse_mac(s) == MAC


@pytest.mark.parametrize("s", ["AA:BB:CC:DD:EE", "GG:BB:CC:DD:EE:FF", "", "aabbccddeeff00", None, "aa:bb:cc:dd:ee:f"])
def test_parse_invalid(s):
    with pytest.raises(ValueError):
        parse_mac(s)


def test_format_mac():
    assert format_mac("AABB.CCDD.EEFF") == "aa:bb:cc:dd:ee:ff"
    assert format_mac("00-11-22-AA-BB-CC") == "00:11:22:aa:bb:cc"


def test_magic_packet():
    p = magic_packet("aa:bb:cc:dd:ee:ff")
    assert len(p) == 102
    assert p[:6] == b"\xff" * 6
    assert p[6:] == MAC * 16


def test_magic_packet_invalid():
    with pytest.raises(ValueError):
        magic_packet("not-a-mac")
