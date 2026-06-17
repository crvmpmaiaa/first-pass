#!/usr/bin/env python3
"""Bake the real engine outputs into a self-contained offline demo.

Reads results/results.json + results/metrics.json (produced by eval/run_eval.py)
and writes demo/index.html with the data inlined — so it opens with a double-click,
no server, no API key, no network (other than web fonts).
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
RESULTS = ROOT / "results"

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>first pass — AI contract triage</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;700;900&family=JetBrains+Mono:wght@500&display=swap" rel="stylesheet">
<style>
:root{
  --paper:#EFECE6; --ink:#1A1A2E; --lavender:#CCCCFF; --mint:#CCFFE6;
  --yellow:#FFFFCC; --pink:#FFCCE6; --purple:#6C47FF;
  --ink-60:rgba(26,26,46,.6); --ink-12:rgba(26,26,46,.12);
}
*{box-sizing:border-box;margin:0;padding:0}
html,body{background:var(--paper);color:var(--ink);
  font-family:'Inter',system-ui,-apple-system,sans-serif;
  -webkit-font-smoothing:antialiased;line-height:1.5}
/* grain overlay — kills flat digital flatness */
body::before{content:"";position:fixed;inset:0;z-index:9999;pointer-events:none;
  opacity:.05;background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='120' height='120'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.9' numOctaves='2'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)'/%3E%3C/svg%3E")}
.mono{font-family:'JetBrains Mono',ui-monospace,monospace;
  text-transform:uppercase;letter-spacing:.14em;font-size:11px}

header{padding:34px 40px 26px;border-bottom:1px solid var(--ink-12)}
.wordmark{font-weight:900;font-size:30px;letter-spacing:-.05em}
.wordmark .dot{color:var(--purple)}
.tagline{margin-top:4px;color:var(--ink-60);max-width:60ch}
.byline{margin-top:2px;color:var(--ink-60);font-size:13px}

.metrics{display:flex;gap:14px;flex-wrap:wrap;margin-top:22px}
.metric{background:var(--lavender);padding:14px 18px;border-radius:14px;
  min-width:120px;box-shadow:2px 3px 0 rgba(108,71,255,.08),0 1px 0 var(--ink-12)}
.metric.alt{background:var(--mint)}
.metric .num{font-weight:900;font-size:26px;letter-spacing:-.04em}
.metric .lab{color:var(--ink-60);margin-top:2px}

.layout{display:grid;grid-template-columns:340px 1fr;gap:0;min-height:60vh}
.queue{border-right:1px solid var(--ink-12);padding:18px 14px}
.queue h2,.detail h2{margin:6px 6px 12px;color:var(--ink-60)}
.row{padding:13px 14px;border-radius:12px;cursor:pointer;margin-bottom:6px;
  border:1px solid transparent;transition:transform .12s,background .12s}
.row:hover{background:#fff}
.row.sel{background:#fff;border-color:var(--ink-12);
  box-shadow:3px 4px 0 rgba(108,71,255,.06)}
.row .fn{font-weight:700}
.row .meta{display:flex;gap:8px;align-items:center;margin-top:7px}
.chip{display:inline-block;padding:3px 9px;border-radius:999px;
  font-family:'JetBrains Mono',ui-monospace,monospace;text-transform:uppercase;
  letter-spacing:.1em;font-size:10px;font-weight:500}
.chip.type{background:var(--ink);color:var(--paper)}
.chip.clear{background:var(--mint)}
.chip.esc{background:var(--pink)}
.chip.esc .dot{color:var(--purple);font-weight:700}

.detail{padding:26px 36px 60px}
.empty{color:var(--ink-60);margin-top:40px}
.sumline{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap;margin-bottom:4px}
.cp{font-weight:900;font-size:24px;letter-spacing:-.03em}
.gate{margin:16px 0 8px;font-weight:700;font-size:15px}
.gate.esc{color:var(--purple)}
.summary{color:var(--ink);margin-bottom:24px;max-width:74ch}

.finding{padding:16px 18px;border-radius:14px;margin-bottom:10px;
  background:#fff;border:1px solid var(--ink-12)}
.finding.escalate{background:var(--pink)}
.finding.acceptable{background:var(--yellow)}
.finding.standard{background:var(--mint)}
.finding .ftop{display:flex;gap:10px;align-items:center;margin-bottom:6px}
.finding .ftitle{font-weight:700}
.finding .pid{color:var(--ink-60)}
.finding .rationale{font-size:14px}
.quote{border-left:3px solid var(--ink-12);padding:4px 0 4px 12px;margin:9px 0;
  color:var(--ink-60);font-size:13.5px;font-style:italic}
.redline{margin-top:9px;font-size:13.5px}
.redline .rl{font-family:'JetBrains Mono',ui-monospace,monospace;font-size:10px;
  letter-spacing:.12em;text-transform:uppercase;color:var(--purple);
  display:block;margin-bottom:3px}
.reply{margin-top:26px;background:#fff;border:1px solid var(--ink-12);
  border-radius:14px;padding:20px 22px;white-space:pre-wrap;font-size:14px;
  box-shadow:4px 5px 0 rgba(108,71,255,.05)}
.reply .rl{display:block;margin-bottom:10px}
.foot{padding:20px 40px;color:var(--ink-60);font-size:12.5px;
  border-top:1px solid var(--ink-12)}
@media(max-width:820px){.layout{grid-template-columns:1fr}
  .queue{border-right:none;border-bottom:1px solid var(--ink-12)}}
</style>
</head>
<body>
<header>
  <div class="wordmark">first pass<span class="dot">.</span></div>
  <div class="tagline">The AI first read on the contract queue. It triages each inbound
    contract, checks every clause against the legal team's playbook, drafts the redlines,
    and decides what a human actually needs to see — so the queue stops being the bottleneck.</div>
  <div class="byline">Prototype · built by Jon Crump · outputs below are real
    <span class="mono" style="text-transform:none;letter-spacing:0">__MODEL__</span> runs, baked in</div>
  <div class="metrics" id="metrics"></div>
</header>

<div class="layout">
  <div class="queue">
    <h2 class="mono">inbound queue</h2>
    <div id="queue"></div>
  </div>
  <div class="detail">
    <h2 class="mono">first pass review</h2>
    <div id="detail"><div class="empty">Select a contract from the queue.</div></div>
  </div>
</div>

<div class="foot">
  The escalation gate is a plain rule, not a model guess: if any clause is marked
  <b>escalate</b>, a human sees it. The model advises; the rule decides. Synthetic
  contracts; fictional counterparties. See the write-up for how this was evaluated —
  including where it fails.
</div>

<script>
const DATA = /*__DATA__*/;
const METRICS = /*__METRICS__*/;

function chipType(t){return t.replace('_',' ');}
function esc(s){return (s||'').replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');}

const m = METRICS;
document.getElementById('metrics').innerHTML = `
  <div class="metric"><div class="num">${Math.round(m.classification_accuracy*100)}%</div><div class="lab">classification accuracy</div></div>
  <div class="metric alt"><div class="num">${Math.round(m.escalation_recall*100)}%</div><div class="lab">escalation recall</div></div>
  <div class="metric"><div class="num">${Math.round(m.escalation_precision*100)}%</div><div class="lab">escalation precision</div></div>
  <div class="metric alt"><div class="num">${m.false_clears.length}</div><div class="lab">false clears (missed)</div></div>
  <div class="metric"><div class="num">${m.avg_seconds_per_contract}s</div><div class="lab">avg / contract</div></div>`;

const q = document.getElementById('queue');
DATA.forEach((d,i)=>{
  const div=document.createElement('div');
  div.className='row'+(i===0?' sel':'');
  div.dataset.i=i;
  const gate = d.escalate
    ? `<span class="chip esc"><span class="dot">●</span> escalate</span>`
    : `<span class="chip clear">auto-clear</span>`;
  div.innerHTML=`<div class="fn">${esc(d.file)}</div>
    <div class="meta"><span class="chip type">${chipType(d.triage.doc_type)}</span>${gate}</div>`;
  div.onclick=()=>{document.querySelectorAll('.row').forEach(r=>r.classList.remove('sel'));
    div.classList.add('sel');render(i);};
  q.appendChild(div);
});

function render(i){
  const d=DATA[i];
  const findings=d.findings.map(f=>{
    const quote = f.clause_quote ? `<div class="quote">${esc(f.clause_quote)}</div>` : '';
    const redline = f.suggested_redline
      ? `<div class="redline"><span class="rl">proposed redline</span>${esc(f.suggested_redline)}</div>` : '';
    return `<div class="finding ${f.assessment}">
      <div class="ftop"><span class="ftitle">${esc(f.title)}</span>
        <span class="chip ${f.assessment==='escalate'?'esc':f.assessment==='acceptable'?'':'clear'}">${f.assessment}</span>
        <span class="pid mono" style="text-transform:none;letter-spacing:0">${esc(f.position_id)}</span></div>
      <div class="rationale">${esc(f.rationale)}</div>${quote}${redline}</div>`;
  }).join('');
  document.getElementById('detail').innerHTML=`
    <div class="sumline"><span class="cp">${esc(d.triage.counterparty)}</span>
      <span class="chip type">${chipType(d.triage.doc_type)}</span>
      <span class="mono" style="text-transform:none;letter-spacing:0;color:var(--ink-60)">priority: ${esc(d.triage.priority)} · ${d.seconds}s</span></div>
    <div class="gate ${d.escalate?'esc':''}">${d.escalate?'→ Escalated to a human':'✓ Safe to auto-clear'}</div>
    <div class="summary">${esc(d.summary)}</div>
    ${findings}
    <div class="reply"><span class="rl mono" style="text-transform:uppercase">draft reply to counterparty</span>${esc(d.reply)}</div>`;
}
render(0);
</script>
</body>
</html>
"""


def main():
    results = json.loads((RESULTS / "results.json").read_text())
    metrics = json.loads((RESULTS / "metrics.json").read_text())
    html = (HTML
            .replace("/*__DATA__*/", json.dumps(results))
            .replace("/*__METRICS__*/", json.dumps(metrics))
            .replace("__MODEL__", metrics.get("model", "")))
    out = ROOT / "demo" / "index.html"
    out.write_text(html)
    print(f"wrote {out}  ({len(html)//1024} KB, {len(results)} contracts)")


if __name__ == "__main__":
    main()
