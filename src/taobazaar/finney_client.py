"""Strict read-only Bittensor Finney JSON-RPC client ($0.00 cost)."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any

from taobazaar.scale_codec import (
    SubnetPoolState,
    decode_all_dynamic_pools,
    decode_neuron_lite_capacity,
)

DEFAULT_FINNEY_ENDPOINTS = (
    "https://entrypoint-finney.opentensor.ai:443",
    "https://bittensor-finney.api.onfinality.io/public",
)

READONLY_RPC_ALLOWLIST = frozenset(
    {
        "chain_getHeader",
        "chain_getBlockHash",
        "system_health",
        "state_call",
    }
)


class ReadOnlyRpcError(RuntimeError):
    """Raised when a mutating RPC method is attempted or all endpoints fail."""


class FinneyReadOnlyClient:
    """Zero-signing, read-only JSON-RPC client for Bittensor Finney."""

    def __init__(
        self,
        endpoints: tuple[str, ...] = DEFAULT_FINNEY_ENDPOINTS,
        timeout_sec: float = 20.0,
    ) -> None:
        self.endpoints = endpoints
        self.timeout_sec = timeout_sec
        self._id = 0

    def call(self, method: str, params: list[Any] | None = None) -> tuple[Any, str, float]:
        if method not in READONLY_RPC_ALLOWLIST:
            raise ReadOnlyRpcError(
                f"Blocked non-allowlisted RPC method '{method}'. Read-only mode permits: {sorted(READONLY_RPC_ALLOWLIST)}"
            )
        self._id += 1
        body = json.dumps(
            {
                "jsonrpc": "2.0",
                "id": self._id,
                "method": method,
                "params": params or [],
            }
        ).encode("utf-8")

        errors: list[str] = []
        for url in self.endpoints:
            t0 = time.perf_counter()
            req = urllib.request.Request(
                url,
                data=body,
                headers={
                    "Content-Type": "application/json",
                    "User-Agent": "TaoBazaar-Track3/0.1",
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
                    payload = json.loads(resp.read().decode("utf-8"))
                latency_ms = round((time.perf_counter() - t0) * 1000.0, 2)
                if "error" in payload:
                    raise ReadOnlyRpcError(f"{url} RPC error: {payload['error']}")
                return payload["result"], url, latency_ms
            except (urllib.error.URLError, TimeoutError, ValueError, ReadOnlyRpcError) as exc:
                errors.append(f"{url}: {exc}")
        raise ReadOnlyRpcError("All Finney endpoints failed: " + " | ".join(errors))

    def get_head_block(self) -> dict[str, Any]:
        hdr, url, latency_ms = self.call("chain_getHeader", [])
        block_number = int(hdr["number"], 16)
        return {
            "block_number": block_number,
            "parent_hash": hdr["parentHash"],
            "endpoint": url,
            "latency_ms": latency_ms,
        }

    def fetch_all_dynamic_pools(self) -> tuple[list[SubnetPoolState], str, float]:
        hex_res, url, latency_ms = self.call(
            "state_call", ["SubnetInfoRuntimeApi_get_all_dynamic_info", "0x"]
        )
        raw = bytes.fromhex(hex_res[2:] if hex_res.startswith("0x") else hex_res)
        return decode_all_dynamic_pools(raw), url, latency_ms

    def fetch_neuron_capacity(self, netuid: int) -> dict[str, Any]:
        param_hex = "0x" + netuid.to_bytes(2, "little").hex()
        hex_res, url, latency_ms = self.call(
            "state_call", ["NeuronInfoRuntimeApi_get_neurons_lite", param_hex]
        )
        raw = bytes.fromhex(hex_res[2:] if hex_res.startswith("0x") else hex_res)
        summary = decode_neuron_lite_capacity(raw)
        summary["rpc_endpoint"] = url
        summary["rpc_latency_ms"] = latency_ms
        return summary
