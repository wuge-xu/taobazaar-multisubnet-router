# TaoBazaar

**Why does a pool with 13% of the budget contribute almost 58% of the simulated slippage?**

[Replay this comparison](https://wuge-xu.github.io/taobazaar-multisubnet-router/walkthrough.html#step-3) · [Try a different budget](https://wuge-xu.github.io/taobazaar-multisubnet-router/) · [Read the pilot plan](https://wuge-xu.github.io/taobazaar-multisubnet-router/walkthrough.html#pitch)

TaoBazaar helps dashboard developers and subnet researchers explain a basket average. It pairs a browser workbench with a Python command that returns the contribution of every pool as JSON. Both use the same historical Finney reserve data.

## Follow one number

Open the Frontier preset with a simulated 150 TAO. SN80 receives 19.5 TAO and its modeled slippage is 36.31 basis points. Multiply by 19.5 / 150 to get **4.7203 basis points** of the basket's **8.1884**. The ratio is about **58%**. This measures one pool's contribution within the current allocation. Removing that pool would require a fresh allocation.

| Question | Run | What to check |
| --- | --- | --- |
| What changes with the budget? | [Balanced, 25 then 250 TAO](https://wuge-xu.github.io/taobazaar-multisubnet-router/walkthrough.html#step-1) | The weighted average moves from 0.63 to 6.25 bps. |
| How much do pools differ? | [Balanced, 250 TAO](https://wuge-xu.github.io/taobazaar-multisubnet-router/walkthrough.html#step-2) | SN64 shows 4.33 bps. SN114 shows 14.86 bps. |
| Which pool drives the result? | [Frontier, 150 TAO](https://wuge-xu.github.io/taobazaar-multisubnet-router/walkthrough.html#step-3) | SN80 contributes about 58% of weighted slippage. |

## Reproduce it locally

Use Python 3.10 or newer. Run the commands from the repository root in an environment of your choice. The package has no third-party runtime dependencies. The first install requires standard Python build tooling. All examples below use the checked-in [snapshot](docs/live_multisubnet_snapshot.json).

```sh
python -m pip install -e .
python -m taobazaar verify --snapshot docs/live_multisubnet_snapshot.json
python -m taobazaar.attribution --budget 150 --strategy embodied_quant_frontier
python -m taobazaar route --budget 250 --strategy balanced_ai_stack
python -m taobazaar render --html workbench.html
```

For pipelines, add `--compact` to the attribution command. Output includes the snapshot digest and time, simulated budget, per-pool allocation, slippage, weighted contribution, and share of total slippage. When total slippage is zero the share is undefined and the JSON field is null. Unicode symbols survive redirection through Windows pipes.

To run the tests, install pytest in your environment and run `python -m pytest -q`. To refresh the inputs separately, run `python -m taobazaar capture --out fresh.json --html fresh.html`. That command needs a reachable Finney endpoint. A fresh capture can change the results.

## Scope and method

The [reader](src/taobazaar/finney_client.py) queries public Subtensor data for pool reserves and aggregate neuron counts. The included capture started with reported block 9,742,291 on 17 December 2026 UTC. It contains SN1, SN4, SN8, SN13, SN44, SN64, SN80 and SN114. The original reader took sequential samples. Its recorded head describes the capture window. The digest lets you compare your file with the bundled reference.

The [router](src/taobazaar/amm_router.py) uses preset weights and 100 allocation steps. For a pool with TAO reserve R, the zero-fee constant-product model gives slippage of 10,000 × input / R basis points. The [attribution module](src/taobazaar/attribution.py) uses the reported two-decimal slippage of each pool and weights it by its actual share of the simulated budget. The browser shows the largest contribution and a breakdown of each pool. Different subnets issue different alpha tokens. Compare their per-pool quantities separately.

All allocations are simulations. The code reads chain state and does not execute orders, request wallet permissions, call inference services or estimate investment returns. The model excludes fees, latency and subsequent market changes.

## Project history

For the [2026 Bittensor Global Hackathon](https://www.hackquest.io/hackathons/2026-Bittensor-Global-Hackathon), this project started with the [December 17 release](https://github.com/wuge-xu/taobazaar-multisubnet-router/commit/a5f15f892dd18a14e9fe3ea1a714374d5d79e496). The subsequent work includes the guided comparison, per-pool attribution, a small-screen layout, and tests of the calculation and Windows output. See the [submission brief](SUBMISSION_DRAFT.md) for the proposed track and pilot.

[MIT license](LICENSE)
