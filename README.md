# TaoBazaar — Multi-Subnet AI Commodity & dTAO Liquidity Router

> **Event**: 2026 Bittensor Global Hackathon (`$17,000 USD` on-chain USDC)  
> **Target Track**: **Track 3 — Build with Bittensor Subnets** (`$3,000 USD`: 1st `$1,500`, 2nd `$1,000`, 5× Community `$100`)  
> **Capital Cost**: `$0.00` (Track 3 does not require Testnet NetUID deployment or spending TAO)  
> **Multi-Subnet Bonus Target**: **8 Distinct Live Finney Subnets** (`>= 5` qualifies for full `+10` bonus points)

---

## 1. What Problem Does TaoBazaar Solve?

Bittensor now hosts **140+ specialized dTAO subnets** producing distinct digital commodities (serverless GPU inference, confidential compute, real-time web/social scraping, financial quant signals, computer vision, embodied robotics, and autonomous agents). However, end-users and AI application builders face two concrete barriers:
1. **Fragmented Commodity Discovery & AMM Slippage**: Routing `TAO` or AI workload budgets blindly into a single thin alpha pool causes high constant-product slippage (`k = tao_in * alpha_in`), while leaving downstream workflows exposed to single-subnet capacity bottlenecks.
2. **Opaque Multi-Subnet Liquidity & Node Capacity**: End-users lack an interactive, zero-dependency tool to compare live Finney pool depth, 24h TAO turnover, emission strength, and active miner/neuron capacity across multiple AI verticals simultaneously.

**TaoBazaar** solves both in a zero-dependency (`Python >= 3.10` stdlib only + self-contained static HTML5 WebCrypto UI) end-user product.

---

## 2. Integrated Bittensor Subnets (8 Distinct Live Finney Subnets)

| NetUID | Subnet Name | Symbol | AI Commodity Vertical | Meaningful Product Role in TaoBazaar |
|---:|---|---|---|---|
| **SN 64** | **Chutes** | `ش` | Compute | Serverless GPU & LLM inference execution liquidity anchor |
| **SN 4** | **Targon** | `δ` | Compute | Confidential compute marketplace redundancy & spillover pool |
| **SN 13** | **Data Universe** | `ν` | Data | Real-time social & web data grounding reserve |
| **SN 1** | **Apex** | `α` | Reasoning | General intelligence & multi-step prompt routing |
| **SN 114** | **bitts.io** | `Є` | Agents | Autonomous multi-agent orchestration layer |
| **SN 8** | **Vanta** | `θ` | Quant | Decentralized financial & prop-firm market signals |
| **SN 44** | **Score** | `ף` | Vision | Computer vision & sports video intelligence |
| **SN 80** | **OpenRoboto** | `ى` | Robotics | Embodied robotics & spatial control models |

---

## 3. Explicit Component Disclosure (Live Read-Only vs Simulation)

- **`LIVE_FINNEY_READONLY_SNAPSHOT`**: Uses a strict read-only Subtensor JSON-RPC allowlist (`chain_getHeader`, `chain_getBlockHash`, `system_health`, `state_call` — mutating methods like `author_submitExtrinsic` are blocked) to fetch live `DynamicInfo` (`tao_in`, `alpha_in`, `alpha_out`, `emission`, `subnet_volume_tao`, `moving_price`) and `NeuronInfoLite` aggregate capacity across all 8 subnets at `$0.00` cost.
- **`OFFLINE_CONSTANT_PRODUCT_AMM_SIMULATION`**: Computes exact constant-product swap quotes (`k = tao_in * alpha_in`, zero-fee baseline) and deficit-driven, slippage-penalized multi-subnet allocations across 4 user strategies (`balanced_ai_stack`, `agent_pipeline`, `low_slippage_yield`, `embodied_quant_frontier`) without signing or broadcasting any on-chain transaction.

---

## 4. Quick Start & Verification

```bash
# 1. Run offline unit tests (SCALE codec, AMM invariants, routing, tamper detection, CLI)
python -m pytest tests -v

# 2. Capture a fresh live Finney 8-subnet snapshot ($0.00 read-only) & render docs/index.html
python -m taobazaar capture --out docs/live_multisubnet_snapshot.json --html docs/index.html --budget 25

# 3. Verify canonical SHA-256 snapshot integrity offline
python -m taobazaar verify --snapshot docs/live_multisubnet_snapshot.json

# 4. Run multi-subnet AMM route optimization for a custom budget & strategy
python -m taobazaar route --snapshot docs/live_multisubnet_snapshot.json --budget 100 --strategy agent_pipeline
```

Open `docs/index.html` in any browser to test live strategy switching, budget AMM slippage simulation, and client-side `window.crypto.subtle.digest('SHA-256', ...)` verification.
