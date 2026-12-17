"""Pure-Python Substrate SCALE codec for Bittensor Subtensor DynamicInfo and NeuronInfoLite."""

from __future__ import annotations

import ipaddress
from dataclasses import dataclass
from typing import Any, Callable, TypeVar

T = TypeVar("T")

RAO_PER_TAO = 1_000_000_000


def rao_to_tao(rao: int) -> float:
    return round(rao / RAO_PER_TAO, 9)


def peru16_to_float(raw: int) -> float:
    return round(raw / 65535.0, 6)


def encode_compact(n: int) -> bytes:
    """Encode non-negative integer as Substrate SCALE compact."""
    if n < 0:
        raise ValueError("Compact integer must be non-negative")
    if n < 64:
        return bytes([(n << 2) | 0b00])
    if n < 16384:
        return ((n << 2) | 0b01).to_bytes(2, "little")
    if n < 1_073_741_824:
        return ((n << 2) | 0b10).to_bytes(4, "little")
    raw = n.to_bytes((n.bit_length() + 7) // 8, "little")
    return bytes([((len(raw) - 4) << 2) | 0b11]) + raw


class ScaleCursor:
    """Sequential cursor over raw Substrate SCALE-encoded bytes."""

    def __init__(self, data: bytes) -> None:
        self._buf = memoryview(data)
        self._pos = 0

    @property
    def remaining(self) -> int:
        return len(self._buf) - self._pos

    def read_bytes(self, n: int) -> bytes:
        if n < 0 or self._pos + n > len(self._buf):
            raise EOFError(f"SCALE EOF at {self._pos}/{len(self._buf)}, need {n} bytes")
        out = bytes(self._buf[self._pos : self._pos + n])
        self._pos += n
        return out

    def u8(self) -> int:
        return self.read_bytes(1)[0]

    def bool(self) -> bool:
        val = self.u8()
        if val not in (0, 1):
            raise ValueError(f"Invalid SCALE bool byte: {val}")
        return val == 1

    def u16(self) -> int:
        return int.from_bytes(self.read_bytes(2), "little")

    def u32(self) -> int:
        return int.from_bytes(self.read_bytes(4), "little")

    def u64(self) -> int:
        return int.from_bytes(self.read_bytes(8), "little")

    def u128(self) -> int:
        return int.from_bytes(self.read_bytes(16), "little")

    def i128(self) -> int:
        return int.from_bytes(self.read_bytes(16), "little", signed=True)

    def compact(self) -> int:
        first = self.u8()
        mode = first & 0b11
        if mode == 0b00:
            return first >> 2
        if mode == 0b01:
            second = self.u8()
            return ((second << 8) | first) >> 2
        if mode == 0b10:
            rest = self.read_bytes(3)
            val = int.from_bytes(bytes([first]) + rest, "little")
            return val >> 2
        byte_len = (first >> 2) + 4
        return int.from_bytes(self.read_bytes(byte_len), "little")

    def account_id(self) -> bytes:
        return self.read_bytes(32)

    def utf8(self) -> str:
        length = self.compact()
        return self.read_bytes(length).decode("utf-8", "replace")

    def compact_u8_text(self) -> str:
        length = self.compact()
        return bytes(self.compact() for _ in range(length)).decode("utf-8", "replace")

    def vec(self, item_fn: Callable[[], T]) -> list[T]:
        count = self.compact()
        return [item_fn() for _ in range(count)]

    def option(self, item_fn: Callable[[], T]) -> T | None:
        tag = self.u8()
        if tag == 0:
            return None
        if tag == 1:
            return item_fn()
        raise ValueError(f"Invalid SCALE Option tag: {tag}")

    def assert_exhausted(self, label: str) -> None:
        if self.remaining != 0:
            raise ValueError(f"{label}: {self.remaining} trailing unparsed SCALE bytes")


@dataclass(frozen=True)
class SubnetPoolState:
    """Decoded on-chain dTAO liquidity and emission snapshot for a single subnet."""

    netuid: int
    subnet_name: str
    token_symbol: str
    tempo: int
    blocks_since_last_step: int
    emission_tao_per_block: float
    tao_in: float
    alpha_in: float
    alpha_out: float
    subnet_volume_tao: float
    moving_price: float
    subnet_url: str
    github_repo: str
    description: str

    @property
    def spot_price_tao(self) -> float:
        if self.alpha_in <= 0:
            return 0.0
        return round(self.tao_in / self.alpha_in, 9)


def _decode_identity(c: ScaleCursor) -> dict[str, str]:
    return {
        "subnet_name": c.utf8(),
        "github_repo": c.utf8(),
        "subnet_contact": c.utf8(),
        "subnet_url": c.utf8(),
        "discord": c.utf8(),
        "description": c.utf8(),
        "logo_url": c.utf8(),
        "additional": c.utf8(),
    }


def _decode_dynamic_entry(c: ScaleCursor) -> SubnetPoolState:
    netuid = c.compact()
    c.account_id()  # owner_hotkey
    c.account_id()  # owner_coldkey
    raw_name = c.compact_u8_text()
    token_symbol = c.compact_u8_text()
    tempo = c.compact()
    _last_step = c.compact()
    blocks_since = c.compact()
    emission_rao = c.compact()
    alpha_in_rao = c.compact()
    alpha_out_rao = c.compact()
    tao_in_rao = c.compact()
    _alpha_out_em = c.compact()
    _alpha_in_em = c.compact()
    _tao_in_em = c.compact()
    _pending_alpha = c.compact()
    _pending_root = c.compact()
    volume_rao = c.compact()
    _registered_at = c.compact()
    ident = c.option(lambda: _decode_identity(c)) or {}
    moving_price = round(c.i128() / (2**32), 12)
    return SubnetPoolState(
        netuid=netuid,
        subnet_name=(ident.get("subnet_name") or raw_name or f"Subnet {netuid}").strip(),
        token_symbol=token_symbol,
        tempo=tempo,
        blocks_since_last_step=blocks_since,
        emission_tao_per_block=rao_to_tao(emission_rao),
        tao_in=rao_to_tao(tao_in_rao),
        alpha_in=rao_to_tao(alpha_in_rao),
        alpha_out=rao_to_tao(alpha_out_rao),
        subnet_volume_tao=rao_to_tao(volume_rao),
        moving_price=moving_price,
        subnet_url=ident.get("subnet_url", "").strip(),
        github_repo=ident.get("github_repo", "").strip(),
        description=ident.get("description", "").strip(),
    )


def decode_all_dynamic_pools(buf: bytes) -> list[SubnetPoolState]:
    """Decode `Vec<Option<DynamicInfo<AccountId>>>` from `SubnetInfoRuntimeApi_get_all_dynamic_info`."""
    c = ScaleCursor(buf)
    items = c.vec(lambda: c.option(lambda: _decode_dynamic_entry(c)))
    c.assert_exhausted("AllDynamicInfo")
    return [item for item in items if item is not None]


def _ip_prefix16(ip_int: int, ip_type: int) -> str:
    if ip_int == 0:
        return ""
    try:
        if ip_type == 4:
            octets = str(ipaddress.IPv4Address(ip_int & 0xFFFF_FFFF)).split(".")
            return f"{octets[0]}.{octets[1]}.0.0/16"
        if ip_type == 6:
            addr = ipaddress.IPv6Address(ip_int).exploded
            return f"{addr[:9]}::/32"
    except ValueError:
        pass
    return ""


def decode_neuron_lite_capacity(buf: bytes) -> dict[str, Any]:
    """Decode `Vec<NeuronInfoLite>` into aggregate miner axon capacity metrics (PII-free)."""
    c = ScaleCursor(buf)
    total_neurons = 0
    active_neurons = 0
    validator_permits = 0
    active_miners_with_axon = 0
    total_stake_tao = 0.0
    prefixes: set[str] = set()
    protocols: dict[str, int] = {}

    def _skip_one() -> None:
        nonlocal total_neurons, active_neurons, validator_permits, active_miners_with_axon, total_stake_tao
        c.account_id()  # hotkey
        c.account_id()  # coldkey
        _uid = c.compact()
        _netuid = c.compact()
        active = c.bool()
        # AxonInfo
        _ax_blk = c.u64()
        _ax_ver = c.u32()
        ax_ip = c.u128()
        ax_port = c.u16()
        ax_ip_type = c.u8()
        ax_proto = c.u8()
        _p1 = c.u8()
        _p2 = c.u8()
        # PrometheusInfo
        _pr_blk = c.u64()
        _pr_ver = c.u32()
        _pr_ip = c.u128()
        _pr_port = c.u16()
        _pr_ip_type = c.u8()
        # stake vec
        stakes = c.vec(lambda: (c.account_id(), c.compact()))
        stake_sum = sum(amt for _, amt in stakes)
        _rank = c.compact()
        _em = c.compact()
        _inc = c.compact()
        _cons = c.compact()
        _trust = c.compact()
        _vtrust = c.compact()
        _div = c.compact()
        _last_upd = c.compact()
        vpermit = c.bool()
        _pruning = c.compact()

        total_neurons += 1
        if active:
            active_neurons += 1
        if vpermit:
            validator_permits += 1
        total_stake_tao += rao_to_tao(stake_sum)
        if active and not vpermit and ax_port > 0 and ax_ip != 0:
            active_miners_with_axon += 1
            pfx = _ip_prefix16(ax_ip, ax_ip_type)
            if pfx:
                prefixes.add(pfx)
            proto_key = f"p{ax_proto}"
            protocols[proto_key] = protocols.get(proto_key, 0) + 1

    c.vec(_skip_one)
    c.assert_exhausted("NeuronInfoLite")
    return {
        "total_neurons": total_neurons,
        "active_neurons": active_neurons,
        "validator_permits": validator_permits,
        "active_miners_with_axon": active_miners_with_axon,
        "unique_network_prefixes": len(prefixes),
        "axon_protocols": protocols,
        "total_stake_tao": round(total_stake_tao, 4),
    }
