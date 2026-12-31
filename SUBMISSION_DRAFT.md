# TaoBazaar | Submission brief

**Proposed track** · Developer Tools & Infrastructure, subnet monitoring and analytics dashboards

[2026 Bittensor Global Hackathon](https://www.hackquest.io/hackathons/2026-Bittensor-Global-Hackathon) · [Source](https://github.com/wuge-xu/taobazaar-multisubnet-router) · [Live product walkthrough](https://wuge-xu.github.io/taobazaar-multisubnet-router/walkthrough.html#step-3) · [Workbench](https://wuge-xu.github.io/taobazaar-multisubnet-router/) · [Written pitch](https://wuge-xu.github.io/taobazaar-multisubnet-router/walkthrough.html#pitch)

## Project

TaoBazaar shows developers which Finney pool drives a simulated basket's slippage. Start with a historical snapshot, change the budget or allocation preset, then inspect each pool's share of the budget and its contribution to the result. A matching Python command exports the breakdown for use in a dashboard or research notebook.

## Walkthrough

1. In [the first comparison](https://wuge-xu.github.io/taobazaar-multisubnet-router/walkthrough.html#step-1), move from a 25 to a 250 TAO simulated budget. The average rises from 0.63 to 6.25 basis points.
2. At [the same 250 TAO budget](https://wuge-xu.github.io/taobazaar-multisubnet-router/walkthrough.html#step-2), compare SN64 at 4.33 bps and SN114 at 14.86 bps.
3. Hold [the Frontier preset at 150 TAO](https://wuge-xu.github.io/taobazaar-multisubnet-router/walkthrough.html#step-3). SN80 has 13% of the budget. Its 36.31 bps contributes 4.7203 bps out of 8.1884 bps across the basket.
4. From an installed checkout, run `python -m taobazaar.attribution --budget 150 --strategy embodied_quant_frontier --compact`. The result carries the snapshot identifier and contribution of every pool. [Setup and methods](README.md)

## Pilot

Recruit subnet analysts and dashboard developers through open-source integrations. Give them the same attribution question in their usual workflow and in TaoBazaar. Measure time to a correct answer, errors separating one pool from the whole basket, and repeat use a week later. If teams reuse the analysis, test an embedded component and paid integration support while keeping the core MIT licensed. This is a proposed pilot. There are no claims of customers or revenue.

## What the repository demonstrates

The first public release on 17 December 2026 included the read-only chain client, reserve snapshot and allocation simulator. The new walkthrough, attribution export and reproducibility tests build on that release. The sample contains on-chain state for eight pools. The tool does not call eight AI services. The project requires no wallet or testnet deployment.
