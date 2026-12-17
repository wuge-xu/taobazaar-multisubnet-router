"""Unit tests for pure-Python Substrate SCALE codec and read-only RPC guard."""

from __future__ import annotations

import ipaddress

import pytest

from taobazaar.finney_client import FinneyReadOnlyClient, ReadOnlyRpcError
from taobazaar.scale_codec import (
    ScaleCursor,
    decode_all_dynamic_pools,
    decode_neuron_lite_capacity,
    encode_compact,
)


def _encode_str(text: str) -> bytes:
    raw = text.encode("utf-8")
    return encode_compact(len(raw)) + raw


def _encode_compact_u8_str(text: str) -> bytes:
    raw = text.encode("utf-8")
    return encode_compact(len(raw)) + b"".join(encode_compact(b) for b in raw)


def test_scale_compact_roundtrip() -> None:
    for val in [0, 1, 63, 64, 16383, 16384, 1_000_000, 10_000_000_000]:
        enc = encode_compact(val)
        c = ScaleCursor(enc)
        assert c.compact() == val
        c.assert_exhausted("compact")


def test_decode_all_dynamic_pools_synthetic() -> None:
    buf = bytearray()
    buf += encode_compact(2)  # Vec len 2
    # Item 0: None
    buf.append(0)
    # Item 1: Some(DynamicInfo)
    buf.append(1)
    buf += encode_compact(64)  # netuid
    buf += b"\x01" * 32  # owner_hotkey
    buf += b"\x02" * 32  # owner_coldkey
    buf += _encode_compact_u8_str("Chutes")
    buf += _encode_compact_u8_str("ch")
    buf += encode_compact(360)  # tempo
    buf += encode_compact(100)  # last_step
    buf += encode_compact(12)  # blocks_since
    buf += encode_compact(2_000_000_000)  # 2 TAO emission
    buf += encode_compact(3_000_000_000_000)  # 3000 alpha_in
    buf += encode_compact(4_000_000_000_000)  # 4000 alpha_out
    buf += encode_compact(150_000_000_000)  # 150 TAO in
    for _ in range(5):
        buf += encode_compact(0)
    buf += encode_compact(500_000_000_000)  # 500 TAO volume
    buf += encode_compact(1000)  # registered_at
    buf.append(1)  # Some(identity)
    buf += _encode_str("Chutes Compute")
    buf += _encode_str("https://github.com/example/chutes")
    buf += _encode_str("")
    buf += _encode_str("https://chutes.ai")
    buf += _encode_str("")
    buf += _encode_str("Serverless AI compute")
    buf += _encode_str("")
    buf += _encode_str("")
    buf += (1 << 32).to_bytes(16, "little", signed=True)  # moving_price = 1.0

    pools = decode_all_dynamic_pools(bytes(buf))
    assert len(pools) == 1
    p = pools[0]
    assert p.netuid == 64
    assert p.subnet_name == "Chutes Compute"
    assert p.tao_in == 150.0
    assert p.alpha_in == 3000.0
    assert p.spot_price_tao == pytest.approx(0.05)
    assert p.moving_price == pytest.approx(1.0)


def test_decode_neuron_lite_capacity_pii_free() -> None:
    buf = bytearray()
    buf += encode_compact(2)  # 2 neurons
    for uid, active, vpermit, ip_str, port in [
        (0, True, False, "198.51.100.42", 8091),
        (1, True, True, "0.0.0.0", 0),
    ]:
        buf += b"\x10" * 32  # hotkey
        buf += b"\x20" * 32  # coldkey
        buf += encode_compact(uid)
        buf += encode_compact(13)  # netuid
        buf.append(1 if active else 0)
        # AxonInfo
        buf += (100).to_bytes(8, "little")
        buf += (1).to_bytes(4, "little")
        ip_int = int(ipaddress.IPv4Address(ip_str))
        buf += ip_int.to_bytes(16, "little")
        buf += port.to_bytes(2, "little")
        buf += bytes([4, 4, 0, 0])
        # PrometheusInfo
        buf += (0).to_bytes(8, "little")
        buf += (0).to_bytes(4, "little")
        buf += (0).to_bytes(16, "little")
        buf += (0).to_bytes(2, "little")
        buf.append(4)
        # stake vec: 1 delegator with 10 TAO
        buf += encode_compact(1)
        buf += b"\x30" * 32
        buf += encode_compact(10_000_000_000)
        for _ in range(8):
            buf += encode_compact(0)
        buf.append(1 if vpermit else 0)
        buf += encode_compact(0)

    cap = decode_neuron_lite_capacity(bytes(buf))
    assert cap["total_neurons"] == 2
    assert cap["active_neurons"] == 2
    assert cap["validator_permits"] == 1
    assert cap["active_miners_with_axon"] == 1
    assert cap["unique_network_prefixes"] == 1
    assert cap["total_stake_tao"] == pytest.approx(20.0)


def test_readonly_rpc_blocks_mutating_methods() -> None:
    client = FinneyReadOnlyClient()
    with pytest.raises(ReadOnlyRpcError, match="Blocked non-allowlisted RPC method"):
        client.call("author_submitExtrinsic", ["0xdeadbeef"])
