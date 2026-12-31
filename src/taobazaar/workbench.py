"""Zero-dependency interactive HTML5 Multi-Subnet AI Commodity & dTAO Workbench generator."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from taobazaar.amm_router import STRATEGIES


def render_workbench_html(snapshot: dict[str, Any]) -> str:
    """Render a self-contained static HTML5 interactive router & WebCrypto verifier."""
    snapshot_json = json.dumps(snapshot, ensure_ascii=False)
    strategies_json = json.dumps(STRATEGIES, ensure_ascii=False)
    head = snapshot.get("head_block", {})
    block_num = head.get("block_number", "N/A")
    endpoint = head.get("endpoint", "Finney")
    captured_at = snapshot.get("captured_at_utc", "")
    digest = snapshot.get("canonical_sha256", "")
    subnet_count = len(snapshot.get("subnets", []))

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%230f172a'/%3E%3Ctext x='50%25' y='54%25' dominant-baseline='middle' text-anchor='middle' font-size='36' fill='%2338bdf8' font-family='monospace'%3E%CF%84%3C/text%3E%3C/svg%3E" />
  <title>TaoBazaar | Finney pool diagnostics</title>
  <style>
    :root {{
      --bg: #070b14;
      --panel: #0f172a;
      --panel-alt: #131f38;
      --border: #1e293b;
      --text: #e2e8f0;
      --muted: #94a3b8;
      --accent: #38bdf8;
      --accent-2: #34d399;
      --warn: #fbbf24;
      --font: ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, sans-serif;
      --mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: var(--font);
      background: radial-gradient(circle at top right, #0f1d3a 0%, var(--bg) 55%);
      color: var(--text);
      line-height: 1.5;
    }}
    .wrap {{ max-width: 1220px; margin: 0 auto; padding: 24px 20px 56px; }}
    header {{
      display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-start;
      gap: 16px; border-bottom: 1px solid var(--border); padding-bottom: 20px; margin-bottom: 22px;
    }}
    h1 {{ margin: 0 0 6px; font-size: 1.75rem; letter-spacing: -0.02em; }}
    .subtitle {{ color: var(--muted); font-size: 0.95rem; max-width: 720px; margin: 0; }}
    .badges {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 10px; }}
    .badge {{
      display: inline-flex; align-items: center; gap: 6px;
      padding: 4px 10px; border-radius: 999px; font-size: 0.78rem; font-family: var(--mono);
      background: #0c1a30; border: 1px solid #1e3a5f; color: var(--accent);
    }}
    .badge.green {{ color: var(--accent-2); border-color: #14532d; background: #052e16; }}
    .badge.amber {{ color: var(--warn); border-color: #78350f; background: #291804; }}
    .grid-4 {{
      display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
      gap: 14px; margin-bottom: 22px;
    }}
    .card {{
      background: var(--panel); border: 1px solid var(--border); border-radius: 12px;
      padding: 16px 18px;
    }}
    .card h3 {{ margin: 0 0 6px; font-size: 0.78rem; text-transform: uppercase; color: var(--muted); letter-spacing: 0.05em; }}
    .metric {{ font-size: 1.45rem; font-weight: 700; font-family: var(--mono); }}
    .sub {{ font-size: 0.8rem; color: var(--muted); margin-top: 4px; }}
    .controls {{
      display: grid; grid-template-columns: 1.4fr 1fr auto; gap: 14px; align-items: end;
      background: var(--panel-alt); border: 1px solid var(--border); border-radius: 12px;
      padding: 18px; margin-bottom: 22px;
    }}
    @media (max-width: 820px) {{ .controls {{ grid-template-columns: 1fr; }} }}
    label {{ display: block; font-size: 0.8rem; color: var(--muted); margin-bottom: 6px; }}
    select, input[type="number"] {{
      width: 100%; padding: 10px 12px; border-radius: 8px; border: 1px solid #334155;
      background: #091020; color: var(--text); font-size: 0.95rem; font-family: var(--mono);
    }}
    button {{
      padding: 10px 18px; border-radius: 8px; border: 1px solid #0284c7;
      background: #0369a1; color: #fff; font-weight: 600; cursor: pointer; font-size: 0.92rem;
    }}
    button:hover {{ background: #0284c7; }}
    table {{
      width: 100%; border-collapse: collapse; background: var(--panel);
      border: 1px solid var(--border); border-radius: 12px; overflow: hidden; margin-bottom: 22px;
    }}
    th, td {{ padding: 11px 12px; text-align: left; border-bottom: 1px solid var(--border); font-size: 0.86rem; }}
    th {{ background: #0c1426; color: var(--muted); font-size: 0.75rem; text-transform: uppercase; letter-spacing: 0.04em; }}
    td.num, th.num {{ text-align: right; font-family: var(--mono); }}
    .bar-bg {{ width: 90px; height: 7px; background: #1e293b; border-radius: 99px; overflow: hidden; display: inline-block; vertical-align: middle; margin-right: 6px; }}
    .bar-fill {{ display:block; height: 100%; background: linear-gradient(90deg, var(--accent), var(--accent-2)); }}
    .pool-grid {{ overflow-x:auto; margin-bottom:22px; border-radius:12px; }}
    .pool-grid table {{ margin-bottom:0; }}
    .controls > div, header > div {{ min-width:0; }}
    header, .proof-box {{ overflow-wrap:anywhere; }}
    #m-alpha {{ color:var(--accent-2); }}
    @media (max-width:540px) {{
      .wrap {{ padding:16px 12px 26px; }}
      .grid-4 {{ grid-template-columns:repeat(2, minmax(0,1fr)); gap:8px; }}
      .card {{ padding:12px; }}
      .metric {{ font-size:1.08rem; }}
      h1 {{ font-size:1.32rem; }}
      .badge {{ font-size:.72rem; }}
      .controls {{ padding:12px; }}
      .controls button {{ width:100%; }}
    }}
    .proof-box {{
      background: var(--panel); border: 1px solid var(--border); border-radius: 12px; padding: 16px 18px;
      font-family: var(--mono); font-size: 0.82rem;
    }}
    .status-pass {{ color: var(--accent-2); font-weight: 700; }}
    .status-fail {{ color: #f87171; font-weight: 700; }}
    footer {{ margin-top: 24px; color: var(--muted); font-size: 0.82rem; text-align: center; }}
  </style>
</head>
<body>
  <div class="wrap">
    <header>
      <div>
        <h1>TaoBazaar · Finney pool diagnostics</h1>
        <p class="subtitle">
          Which pool contributes the most slippage? Change the simulated budget or preset to compare
          <strong>{subnet_count} historical Finney pools</strong>. Each pool has its own alpha token.
        </p>
        <div class="badges">
          <span class="badge green">Snapshot #{block_num}</span>
          <span class="badge">Offline simulation</span>
          <span class="badge amber">Zero-fee model</span>
        </div>
      </div>
      <div style="text-align:right; font-family:var(--mono); font-size:0.8rem; color:var(--muted);">
        <div>Captured: {captured_at}</div>
        <div>RPC: {endpoint}</div>
      </div>
    </header>

    <section class="grid-4">
      <div class="card">
        <h3>Subnets Utilized</h3>
        <div class="metric" id="m-subnets">{subnet_count}</div>
        <div class="sub" id="m-verticals">7 AI commodity verticals</div>
      </div>
      <div class="card">
        <h3>Top slippage contributor</h3>
        <div class="metric" id="m-alpha">-</div>
        <div class="sub" id="m-budget"></div>
      </div>
      <div class="card">
        <h3>Weighted Avg Slippage</h3>
        <div class="metric" id="m-slippage">-</div>
        <div class="sub">Constant-product k = τ × α</div>
      </div>
      <div class="card">
        <h3>Snapshot block</h3>
        <div class="metric">#{block_num}</div>
        <div class="sub">SHA-256 Receipt Sealed</div>
      </div>
    </section>

    <section class="controls">
      <div>
        <label for="strategy-select">Allocation preset</label>
        <select id="strategy-select"></select>
      </div>
      <div>
        <label for="budget-input">Allocation Budget (TAO)</label>
        <input id="budget-input" type="number" min="0.1" max="50000" step="0.01" required value="25" />
      </div>
      <div>
        <button id="route-btn" type="button">Run simulation</button>
      </div>
    </section>

    <div class="pool-grid" tabindex="0" role="region" aria-label="Pool comparison">
    <table>
      <thead>
        <tr>
          <th>Subnet</th>
          <th>Vertical &amp; Commodity Role</th>
          <th class="num">Pool Depth (τ)</th>
          <th class="num">Spot (τ/α)</th>
          <th class="num">Allocated (τ)</th>
          <th>Share</th>
          <th class="num">Alpha Out</th>
          <th class="num">Slippage</th>
          <th class="num">Active Nodes</th>
          <th class="num">Contribution (bps)</th>
        </tr>
      </thead>
      <tbody id="route-tbody"></tbody>
    </table>
    </div>

    <section class="proof-box">
      <div style="display:flex; justify-content:space-between; flex-wrap:wrap; gap:10px; align-items:center; margin-bottom:8px;">
        <strong>Client-Side WebCrypto Canonical SHA-256 Verification</strong>
        <span id="verify-status">Checking...</span>
      </div>
      <div>Expected Digest: <span id="expected-digest">{digest}</span></div>
      <div>Computed Digest: <span id="actual-digest">computing...</span></div>
    </section>

    <footer>
      TaoBazaar · 2026 Bittensor Global Hackathon · MIT License · This analysis uses historical reserves and simulated allocations. No trades are executed.
    </footer>
  </div>

  <script>
    const SNAPSHOT = {snapshot_json};
    const STRATEGIES = {strategies_json};

    const CATALOG_META = {{
      64: {{ vertical: "Compute", role: "Serverless GPU & LLM Inference (Chutes)" }},
      4:  {{ vertical: "Compute", role: "Confidential Compute Marketplace (Targon)" }},
      13: {{ vertical: "Data", role: "Real-Time Social & Web Data (Data Universe)" }},
      1:  {{ vertical: "Reasoning", role: "General Intelligence & Prompting (Apex)" }},
      114:{{ vertical: "Agents", role: "Autonomous AI Agents (bitts.io)" }},
      8:  {{ vertical: "Quant", role: "Decentralized Quant Signals (Vanta)" }},
      44: {{ vertical: "Vision", role: "Computer Vision Intelligence (Score)" }},
      80: {{ vertical: "Robotics", role: "Embodied Robotics Models (OpenRoboto)" }}
    }};

    function quoteSwap(taoIn, alphaIn, deltaTao) {{
      const spot = taoIn / alphaIn;
      if (deltaTao <= 0) return {{ alphaOut: 0, spot, eff: spot, slippageBps: 0 }};
      const newTao = taoIn + deltaTao;
      const alphaOut = alphaIn * (deltaTao / newTao);
      const eff = newTao / alphaIn;
      const slippageBps = Number((deltaTao / taoIn * 10000).toFixed(2));
      return {{ alphaOut, spot, eff, slippageBps }};
    }}

    function scoreSubnet(s, stratKey) {{
      const st = STRATEGIES[stratKey];
      const meta = CATALOG_META[s.netuid] || {{ vertical: "Compute" }};
      const vw = st.vertical_weights[meta.vertical] || 0;
      if (vw <= 0) return 0;
      const taoIn = Math.max(Number(s.tao_in || 0), 1);
      const vol = Math.max(Number(s.subnet_volume_tao || 0), 0);
      const em = Math.max(Number(s.emission_tao_per_block || 0), 0);
      const activeN = Math.max(Number((s.capacity && s.capacity.active_neurons) || 0), 1);
      const liq = Math.pow(taoIn, 0.35) / 10;
      const turn = 1 + Math.pow(Math.min(vol / taoIn, 200), 0.25) * 0.2;
      const emSc = 1 + Math.min(em * 5, 2);
      const capSc = 1 + Math.min(activeN / 256, 1) * 0.25;
      return vw * Math.pow(liq, st.slippage_aversion) * turn * emSc * capSc;
    }}

    function runOptimize() {{
      const stratKey = document.getElementById("strategy-select").value;
      const input = document.getElementById("budget-input");
      if (!input.reportValidity()) return;
      const budget = input.valueAsNumber;
      const st = STRATEGIES[stratKey];
      const eligible = SNAPSHOT.subnets
        .map(s => ({{ s, sc: scoreSubnet(s, stratKey) }}))
        .filter(x => x.sc > 0 && x.s.tao_in > 0 && x.s.alpha_in > 0);

      const totalRaw = eligible.reduce((acc, x) => acc + x.sc, 0);
      const targetShare = Object.fromEntries(eligible.map(x => [x.s.netuid, x.sc / totalRaw]));
      const alloc = Object.fromEntries(eligible.map(x => [x.s.netuid, 0]));
      const steps = 100;
      const tranche = budget / steps;
      for (let i = 0; i < steps; i++) {{
        let bestId = eligible[0].s.netuid;
        let bestMarg = -1;
        for (const item of eligible) {{
          const nid = item.s.netuid;
          const curShare = alloc[nid] / budget;
          const q = quoteSwap(item.s.tao_in, item.s.alpha_in, alloc[nid] + tranche);
          const deficit = Math.max(targetShare[nid] - curShare, 0) + (targetShare[nid] * 0.01);
          const pen = 1 + (q.slippageBps / 50) * st.slippage_aversion;
          const marg = deficit / pen;
          if (marg > bestMarg) {{
            bestMarg = marg;
            bestId = nid;
          }}
        }}
        alloc[bestId] += tranche;
      }}

      const rows = eligible
        .map(x => x.s)
        .filter(s => alloc[s.netuid] > 1e-9)
        .map(s => {{
          const amt = alloc[s.netuid];
          const q = quoteSwap(s.tao_in, s.alpha_in, amt);
          const meta = CATALOG_META[s.netuid] || {{ vertical: s.vertical, role: s.commodity_role }};
          return {{ s, amt, q, meta }};
        }})
        .sort((a, b) => b.amt - a.amt);

      let top = null;
      let slipWeighted = 0;
      const verts = new Set();
      const tbody = document.getElementById("route-tbody");
      tbody.innerHTML = "";
      for (const r of rows) {{
        const contribution = r.q.slippageBps * r.amt / budget;
        if (!top || contribution > top.contribution) top = {{ row:r, contribution }};
        slipWeighted += r.q.slippageBps * r.amt;
        verts.add(r.meta.vertical);
        const pct = (r.amt / budget) * 100;
        const tr = document.createElement("tr");
        tr.innerHTML = `
          <td><strong>SN${{r.s.netuid}} · ${{r.s.subnet_name}}</strong> <span style="color:var(--muted)">(${{r.s.token_symbol}})</span></td>
          <td><span class="badge">${{r.meta.vertical}}</span> ${{r.meta.role}}</td>
          <td class="num">${{Number(r.s.tao_in).toLocaleString(undefined, {{maximumFractionDigits:1}})}} τ</td>
          <td class="num">${{r.q.spot.toFixed(6)}}</td>
          <td class="num"><strong>${{r.amt.toFixed(2)}} τ</strong></td>
          <td><span class="bar-bg"><span class="bar-fill" style="width:${{pct.toFixed(1)}}%"></span></span>${{pct.toFixed(1)}}%</td>
          <td class="num">${{r.q.alphaOut.toFixed(2)}}</td>
          <td class="num">${{r.q.slippageBps.toFixed(2)}} bps</td>
          <td class="num">${{(r.s.capacity && r.s.capacity.active_neurons) || 0}}/${{(r.s.capacity && r.s.capacity.total_neurons) || 256}}</td>
          <td class="num">${{contribution.toFixed(4)}}</td>
        `;
        tbody.appendChild(tr);
      }}
      document.getElementById("m-subnets").textContent = String(rows.length);
      document.getElementById("m-verticals").textContent = `${{verts.size}} distinct verticals`;
      const average = slipWeighted / budget;
      document.getElementById("m-alpha").textContent = average > 0
        ? `SN${{top.row.s.netuid}} · ${{(100 * top.contribution / average).toFixed(1)}}%` : "—";
      document.getElementById("m-budget").textContent = average > 0
        ? `${{top.contribution.toFixed(4)}} bps from ${{(100 * top.row.amt / budget).toFixed(1)}}% of the budget`
        : "Below display precision";
      document.getElementById("m-slippage").textContent = `${{(slipWeighted / budget).toFixed(2)}} bps`;
    }}

    function sortKeysDeep(val) {{
      if (Array.isArray(val)) return val.map(sortKeysDeep);
      if (val && typeof val === "object") {{
        const out = {{}};
        for (const k of Object.keys(val).sort()) out[k] = sortKeysDeep(val[k]);
        return out;
      }}
      return val;
    }}

    async function verifyReceipt() {{
      const statusEl = document.getElementById("verify-status");
      const actualEl = document.getElementById("actual-digest");
      try {{
        const clean = {{ ...SNAPSHOT }};
        const expected = clean.canonical_sha256;
        delete clean.canonical_sha256;
        const canonical = JSON.stringify(sortKeysDeep(clean));
        const buf = new TextEncoder().encode(canonical);
        const hashBuf = await crypto.subtle.digest("SHA-256", buf);
        const hex = Array.from(new Uint8Array(hashBuf)).map(b => b.toString(16).padStart(2, "0")).join("");
        actualEl.textContent = hex;
        if (hex === expected) {{
          statusEl.textContent = "WEBCRYPTO SHA-256 VERIFIED";
          statusEl.className = "status-pass";
        }} else {{
          statusEl.textContent = "MISMATCH (canonical float formatting)";
          statusEl.className = "status-fail";
        }}
      }} catch (err) {{
        actualEl.textContent = String(err);
        statusEl.textContent = "ERROR";
        statusEl.className = "status-fail";
      }}
    }}

    const sel = document.getElementById("strategy-select");
    for (const [k, v] of Object.entries(STRATEGIES)) {{
      const opt = document.createElement("option");
      opt.value = k;
      opt.textContent = v.label;
      sel.appendChild(opt);
    }}
    document.getElementById("route-btn").addEventListener("click", runOptimize);
    sel.addEventListener("change", runOptimize);
    document.getElementById("budget-input").addEventListener("input", function () {{
      if (this.validity.valid) runOptimize();
      else {{
        for (const id of ["m-subnets", "m-verticals", "m-alpha", "m-budget", "m-slippage"]) {{
          document.getElementById(id).textContent = "—";
        }}
        document.getElementById("route-tbody").replaceChildren();
      }}
    }});
    runOptimize();
    verifyReceipt();
  </script>
</body>
</html>
"""


def write_workbench(snapshot: dict[str, Any], out_path: str | Path) -> Path:
    dest = Path(out_path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(render_workbench_html(snapshot), encoding="utf-8")
    return dest
