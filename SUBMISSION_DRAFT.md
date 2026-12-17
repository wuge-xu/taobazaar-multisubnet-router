# 2026 Bittensor Global Hackathon Submission Draft — Track 3 (`HackQuest`)

> **Event**: 2026 Bittensor Global Hackathon (`$17,000 USD` Total Pool, on-chain USDC)  
> **Target Track**: **Track 3 — Build with Bittensor Subnets** (`$3,000 USD`: 1st `$1,500`, 2nd `$1,000`, 5× Community `$100`)  
> **HackQuest URL**: `https://www.hackquest.io/hackathons/2026-Bittensor-Global-Hackathon`  
> **Deadline**: `2027-01-19 23:59 (UTC+8)` / `2027-01-19 15:59 UTC`  
> **Capital Cost**: `$0.00` (Track 3 does **not** require Testnet NetUID deployment or spending TAO)  
> **Multi-Subnet Bonus Target**: **8 Distinct Live Finney Subnets** (`>= 5` qualifies for full `+10` bonus points)

---

## 1. 4 Core HackQuest Submission Links

1. **GitHub Repository (`main`)**: `https://github.com/wuge-xu/taobazaar-multisubnet-router`
2. **Live App / Workbench URL (GitHub Pages)**: `https://wuge-xu.github.io/taobazaar-multisubnet-router/`
3. **Demo Video (`100.99s`, 1080p H.264/AAC narrated)**:
   - Direct Pages MP4: `https://wuge-xu.github.io/taobazaar-multisubnet-router/demo/taobazaar-demo.mp4`
   - GitHub Blob: `https://github.com/wuge-xu/taobazaar-multisubnet-router/blob/main/docs/demo/taobazaar-demo.mp4`
   - Local File: `workspace/hackathon_mvps/bittensor_track3_taobazaar/docs/demo/taobazaar-demo.mp4` (`5,292,537` bytes)
4. **X (Twitter) Post**: *(Draft in Section 5 below — publish from account & paste tweet URL at submission)*

---

## 2. HackQuest Track 3 Field-by-Field Mapping (Copy-Paste Ready)

| HackQuest Field | Value to Paste |
|---|---|
| **Project Name** | `TaoBazaar` |
| **Selected Track** | `Track 3: Build with Bittensor Subnets` |
| **One-Line Tagline** | `Zero-dependency multi-subnet AI commodity & dTAO constant-product liquidity router integrating 8 live Bittensor Finney subnets.` |
| **GitHub Repository** | `https://github.com/wuge-xu/taobazaar-multisubnet-router` |
| **Live Demo / App URL** | `https://wuge-xu.github.io/taobazaar-multisubnet-router/` |
| **Demo Video** | `https://wuge-xu.github.io/taobazaar-multisubnet-router/demo/taobazaar-demo.mp4` *(or upload `docs/demo/taobazaar-demo.mp4`)* |
| **Testnet NetUID** | `N/A — Track 3 Build with Bittensor Subnets (NetUID deployment only required for Track 1)` |
| **Independent Codebase Note** | `100% separate end-user product and codebase (wuge-xu/taobazaar-multisubnet-router) from Track 2 developer CLI (wuge-xu/bittensor-subnet-auditor)` |

---

## 3. Project Description & Track 3 Criteria Alignment

### Project Description (Copy-Paste Ready)
> **TaoBazaar** is a zero-dependency (`Python >= 3.10` stdlib only + self-contained static HTML5 WebCrypto UI) multi-subnet AI commodity portfolio optimizer and constant-product dTAO liquidity router built on **8 distinct live Bittensor Finney subnets** spanning 7 AI commodity verticals (Compute, Data, Reasoning, Agents, Quant, Vision, and Robotics).
>
> - **`LIVE_FINNEY_READONLY_SNAPSHOT`**: Connects to public Opentensor Finney Subtensor RPC via a strict read-only JSON-RPC allowlist (`chain_getHeader`, `chain_getBlockHash`, `system_health`, `state_call` — mutating methods like `author_submitExtrinsic` are blocked) and decodes Substrate SCALE `DynamicInfo` & `NeuronInfoLite` bytes directly at `$0.00` gas cost.
> - **`OFFLINE_CONSTANT_PRODUCT_AMM_SIMULATION`**: Computes exact constant-product swap quotes (`k = tao_in * alpha_in`) and deficit-driven, slippage-penalized multi-subnet allocations across 4 selectable AI strategies (`balanced_ai_stack`, `agent_pipeline`, `low_slippage_yield`, `embodied_quant_frontier`) without signing or broadcasting transactions.
> - **End-to-End Cryptographic Verifiability**: Every captured snapshot is sealed with a canonical SHA-256 receipt (`taobazaar/v1`) verifiable both offline via `taobazaar verify` and directly in-browser using `window.crypto.subtle.digest('SHA-256', ...)`.

### Judging Criteria Alignment
- **Multi-Subnet Bonus (`+10` points for `>= 5` subnets)**: Integrates **8 distinct live Finney subnets** with concrete product routing roles across 7 verticals.
- **Practical Utility & Execution**: Solves single-pool dTAO AMM slippage and fragmented AI commodity discovery for builders allocating TAO/alpha across compute, data, reasoning, agents, quant, vision, and robotics subnets.
- **Zero-Dependency Portability**: `pip install -e .` requires zero external packages; `docs/index.html` runs completely client-side with zero external CDNs.

---

## 4. Multi-Subnet Integration Proof (8 Distinct Subnets — Eligible for Full `+10` Bonus)

Captured live read-only at Finney block **`#9,742,291`** (`canonical_sha256`: `b06663a6fa28f31741ad536ca305c0c69e2733f48b667719ba3b295bee0177c2`, `$0.00` gas):

| NetUID | Subnet | Vertical | Commodity Role in TaoBazaar |
|---:|---|---|---|
| **SN 64** | `Chutes` | Compute | Serverless GPU & LLM inference execution liquidity anchor (`184,643.77 τ` pool) |
| **SN 4** | `Targon` | Compute | Confidential compute marketplace redundancy (`132,915.15 τ` pool) |
| **SN 8** | `Vanta` | Quant | Decentralized financial & prop-firm market signals (`93,534.29 τ` pool) |
| **SN 44** | `Score` | Vision | Computer vision & video intelligence (`56,472.49 τ` pool, `6` direct P2P miner axons) |
| **SN 1** | `Apex` | Reasoning | Multi-step prompting & general intelligence (`19,822.48 τ` pool) |
| **SN 13** | `Data Universe` | Data | Real-time social & web data grounding (`15,461.45 τ` pool, `34` direct P2P miner axons) |
| **SN 114** | `bitts.io` | Agents | Autonomous multi-agent orchestration (`10,096.32 τ` pool) |
| **SN 80** | `OpenRoboto` | Robotics | Embodied robotics & spatial control models (`5,370.23 τ` pool) |

---

## 5. X (Twitter) English Post Draft

```text
Just launched TaoBazaar for the 2026 @bittensor_ Global Hackathon (Track 3: Build with Bittensor Subnets)!

A zero-dependency multi-subnet AI commodity & dTAO constant-product liquidity router integrating 8 live Finney subnets across 7 verticals ($0.00 TAO gas):
- SN64 Chutes & SN4 Targon (Compute)
- SN13 Data Universe (Data) + SN1 Apex (Reasoning) + SN114 bitts.io (Agents)
- SN8 Vanta (Quant) + SN44 Score (Vision) + SN80 OpenRoboto (Robotics)
- Pure-Python SCALE decoder, slippage-penalized routing & in-browser WebCrypto SHA-256 verification

Live Workbench: https://wuge-xu.github.io/taobazaar-multisubnet-router/
Repo: https://github.com/wuge-xu/taobazaar-multisubnet-router
Demo Video: https://wuge-xu.github.io/taobazaar-multisubnet-router/demo/taobazaar-demo.mp4

#Bittensor #TAO #dTAO #Subnets #Web3AI #OpenSource
```

---

## 6. Verification Checklist

- [x] **Offline Unit Tests**: `.venv\Scripts\python.exe -m pytest workspace/hackathon_mvps/bittensor_track3_taobazaar/tests -v` -> `9/9` passing
- [x] **Live Finney Multi-Subnet Capture (`$0.00`)**: `docs/live_multisubnet_snapshot.json` (Block `#9,742,291`, `8` subnets, `taobazaar verify` passed, `sha256=b06663a6fa28f31741ad536ca305c0c69e2733f48b667719ba3b295bee0177c2`)
- [x] **Leak Guard**: `.venv\Scripts\python.exe scripts/leak_guard.py workspace/hackathon_mvps/bittensor_track3_taobazaar` -> `0` leaks
- [x] **Playwright Chrome 1440x900 Screenshots**: `docs/demo/taobazaar_workbench_full.png`, `docs/demo/workbench_main.png`, `docs/demo/webcrypto_verification.png`, `docs/demo/dtao_route_8subnets_250tao.png`, `docs/demo/dtao_route_agent_100tao.png` (`WEBCRYPTO SHA-256 VERIFIED`, `console_errors=0`, `page_errors=0`)
- [x] **1080p H.264/AAC Narrated Demo Video**: `docs/demo/taobazaar-demo.mp4` (`100.99s`, `1920x1080` `h264`/`aac`, `5,292,537` bytes, includes real CLI verify/route output + live Playwright interactive routing)
- [x] **Public GitHub Repo (`main`)**: `https://github.com/wuge-xu/taobazaar-multisubnet-router`
- [x] **GitHub Pages Live (`HTTP 200`)**: `https://wuge-xu.github.io/taobazaar-multisubnet-router/` (`index.html`, `live_multisubnet_snapshot.json`, `demo/taobazaar-demo.mp4`)
- [ ] **Submit on HackQuest**: Open `https://www.hackquest.io/hackathons/2026-Bittensor-Global-Hackathon`, register under **Track 3: Build with Bittensor Subnets**, post X draft & paste repo + GitHub Pages URL + demo video before `2027-01-19 23:59 (UTC+8)`.
