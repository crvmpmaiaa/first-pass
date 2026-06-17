#!/usr/bin/env python3
"""Generate writeup.html from the real run, then print it to writeup.pdf.

Reads results/metrics.json and the two preview images in demo/. After running
this, produce the PDF with headless Chrome:

  python make_writeup.py
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless \
      --disable-gpu --no-pdf-header-footer \
      --print-to-pdf=writeup.pdf "file://$PWD/writeup.html"
"""

import base64
import json
import os
from pathlib import Path

ROOT = Path(os.path.dirname(os.path.abspath(__file__)))
m = json.loads((ROOT / "results" / "metrics.json").read_text())


def b64(p):
    return base64.b64encode((ROOT / p).read_bytes()).decode()

overview = b64("demo/preview-overview.png")
escalation = b64("demo/preview-escalation.png")
pct = lambda x: f"{round(x*100)}%"

HTML = f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;700;900&family=JetBrains+Mono:wght@500&display=swap" rel="stylesheet">
<style>
@page {{ size:A4; margin:17mm 16mm; }}
:root{{--paper:#EFECE6;--ink:#1A1A2E;--lav:#CCCCFF;--mint:#CCFFE6;--yellow:#FFFFCC;--pink:#FFCCE6;--purple:#6C47FF;--ink60:rgba(26,26,46,.62);--ink12:rgba(26,26,46,.12);}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:'Inter',system-ui,sans-serif;color:var(--ink);line-height:1.52;font-size:11.3pt;-webkit-print-color-adjust:exact;print-color-adjust:exact;}}
h1.word{{font-weight:900;font-size:34pt;letter-spacing:-.05em;line-height:1}}
h1.word .dot{{color:var(--purple)}}
.sub{{font-weight:700;font-size:13pt;margin-top:6px;letter-spacing:-.02em}}
.meta{{margin-top:6px;font-family:'JetBrains Mono',monospace;font-size:9pt;color:var(--ink60)}}
h2{{font-weight:900;font-size:15pt;letter-spacing:-.03em;margin:22px 0 7px;break-after:avoid}}
p{{margin:0 0 9px}} .lead{{font-size:11.8pt}}
strong{{font-weight:700}}
ol,ul{{margin:0 0 10px 18px}} li{{margin-bottom:4px}}
figure{{margin:12px 0;break-inside:avoid}}
figure img{{width:100%;border:1px solid var(--ink12);border-radius:10px}}
figcaption{{margin-top:5px;font-size:9pt;color:var(--ink60)}}
table.metrics{{width:100%;border-collapse:collapse;margin:10px 0 4px;break-inside:avoid}}
table.metrics td{{padding:11px 12px;border:1px solid var(--ink12);text-align:center}}
table.metrics td .n{{font-weight:900;font-size:19pt;letter-spacing:-.03em;display:block}}
table.metrics td .l{{font-size:8.5pt;color:var(--ink60);text-transform:uppercase;letter-spacing:.08em}}
td.hot .n{{color:var(--purple)}}
.callout{{background:var(--lav);border-radius:12px;padding:13px 16px;margin:12px 0;break-inside:avoid}}
.callout.mint{{background:var(--mint)}}
.foot{{margin-top:22px;padding-top:10px;border-top:1px solid var(--ink12);font-size:9pt;color:var(--ink60)}}
.kicker{{break-before:page}}
</style></head><body>

<h1 class="word">first pass<span class="dot">.</span></h1>
<div class="sub">The AI first read on the contract queue.</div>
<div class="meta">PortSwigger · AI Pioneer task &nbsp;·&nbsp; Jon Crump &nbsp;·&nbsp; June 2026</div>
<div class="meta" style="margin-top:3px">Live demo: https://crvmpmaiaa.github.io/first-pass/ &nbsp;·&nbsp; Code: github.com/crvmpmaiaa/first-pass</div>

<h2>The opportunity</h2>
<p class="lead">You asked how AI could help your legal team clear its contract queue. So I built a working thing that does it, ran it, and measured whether it helps. The honest numbers are below — including where it falls down.</p>
<p>First, the reframe, because spotting it is half the job. The queue isn't a reading problem. It's a triage-and-drafting problem. Eighty percent boilerplate. The same redlines you've seen a hundred times. A person reads every one anyway, and at quarter-end the queue outruns the day.</p>
<p>That's not work that needs a lawyer's judgement. It's work that needs a lawyer's judgement applied once, written down, then repeated. Repetition is what machines are for. So First Pass doesn't replace the lawyer. It does the first pass, and hands a human the 20% that actually needs one.</p>

<h2>What I built</h2>
<p>First Pass takes an inbound contract and runs five steps:</p>
<ol>
<li><strong>Triage</strong> — classify the document (mutual NDA / order form / other) and set a priority.</li>
<li><strong>Playbook check</strong> — compare every clause against your standard positions, marking each <em>standard</em>, <em>acceptable</em>, or <em>escalate</em>.</li>
<li><strong>Redline</strong> — draft the edit for anything off-standard, from the edits you've made before.</li>
<li><strong>Escalation gate</strong> — decide what a human must see.</li>
<li><strong>Reply draft</strong> — write the response email to the counterparty.</li>
</ol>
<p>The playbook is the heart of it: plain-English YAML that says, for each clause, what's fine, what you'll accept without a lawyer, and what must escalate — plus the edit you'd normally propose. A lawyer can read and change it without touching code. <strong>The legal team owns the positions. The engine just applies them.</strong></p>
<p>One distinction I was careful about: most positions are <em>commercial preference</em> — term length, payment terms, uplift caps — not law. A couple are anchored to actual legislation, and only those carry a citation the engine repeats in its rationale: the data-protection position to <strong>UK GDPR Article 28</strong> and the <strong>Data Protection Act 2018</strong>, the liability carve-out to the <strong>Unfair Contract Terms Act 1977, s.2(1)</strong> (you can't contract out of liability for death or personal injury from negligence). I verified each against legislation.gov.uk rather than citing from memory — wrong law is worse than no law.</p>
<div class="callout"><strong>One design decision worth flagging.</strong> Step 4 — the gate that protects you — is plain code, not a model call. The model assesses each clause; a dead-simple rule does the deciding: if anything is marked <em>escalate</em>, a human sees it. I don't want the part that guards your risk to be the part that can hallucinate. The model advises. The rule decides.</div>
<figure><img src="data:image/png;base64,{overview}"><figcaption>The demo — live at <strong>crvmpmaiaa.github.io/first-pass</strong> (or open demo/index.html from the repo; it runs offline). Real engine output on the sample queue: triage, the clause-by-clause review, drafted redlines, and the escalate / auto-clear call.</figcaption></figure>

<h2 class="kicker">Does it actually help?</h2>
<p>You said you're as interested in the evals as the build. So am I — a demo that looks clever proves nothing. I hand-labelled all eight sample contracts <em>before</em> running the engine: which clauses should reach a human, which are fine. Then I scored the engine against my own labels.</p>
<table class="metrics"><tr>
<td><span class="n">{pct(m['classification_accuracy'])}</span><span class="l">classification</span></td>
<td><span class="n">{pct(m['escalation_recall'])}</span><span class="l">escalation recall</span></td>
<td><span class="n">{pct(m['escalation_precision'])}</span><span class="l">escalation precision</span></td>
<td class="hot"><span class="n">{len(m['false_clears'])}</span><span class="l">false clears</span></td>
<td><span class="n">{m['avg_seconds_per_contract']}s</span><span class="l">per contract</span></td>
</tr></table>
<p>The number I care about most is <strong>false clears</strong> — a contract waved through that should have gone to a human. In legal, that's the error that bites. Zero, on this set ({m['escalations_true_positive']} genuine escalations, all caught, none missed).</p>
<p>And it caught the hard ones. On a health-systems order form there was no data-processing addendum at all — not a bad clause, an <em>absent</em> one, where the customer clearly handles patient data. It flagged the absence. That's the difference between a keyword search and something that understands what a contract is supposed to contain.</p>
<figure><img src="data:image/png;base64,{escalation}"><figcaption>An escalation: uncapped renewal uplift, a 90-day renewal notice, and one-way unlimited liability — each flagged, with the proposed redline from the playbook, the whole thing routed to a human.</figcaption></figure>

<h2>Where it breaks — the part most people skip</h2>
<p>The honest bit, because I'd rather you trust me than be impressed by me.</p>
<p>Perfect scores on eight contracts are a green light, not a finish line. <strong>I wrote those contracts and I wrote the labels.</strong> That's designer's bias, and it flatters the model. The deviations are cleaner-cut than the real world's. Real contracts arrive as scanned PDFs, as tracked-changes Word, with clauses worded ten different ways — and with the genuinely novel terms that are exactly the ones you'd want flagged. So the score I trust isn't 100%. It's "good enough on a toy set to be worth testing on a real one."</p>
<p>Three things would need to be true before this touches a live contract:</p>
<ul>
<li>a <strong>real gold set</strong>, built from your last six months of actual redline decisions — not my synthetic ones;</li>
<li>the <strong>playbook signed off by your team</strong> — it encodes your risk appetite, and that's not mine to invent;</li>
<li>the gate stays <strong>conservative</strong> — when in doubt, escalate. A false alarm costs a lawyer five minutes. A false clear can cost a great deal more.</li>
</ul>
<p>And it will meet things it shouldn't touch. Anything that isn't a clean NDA or order form should land in your inbox untouched, marked <em>other</em>. Knowing what not to automate is most of the job.</p>

<h2>The opinionated bit — on tools</h2>
<p>You want a sharp view on which tools are good for what. Here's mine, on this problem.</p>
<p><strong>The model isn't the moat.</strong> This is a thin layer over a frontier model — I used Claude Opus 4.8 for the judgement, because the clause-by-clause call is where being right matters. Triage is easy enough to run on something cheaper and faster, like Haiku, and you'd barely notice. Model choice is a one-line config.</p>
<div class="callout mint">What's actually valuable is the <strong>playbook and the eval set</strong>. The model is a commodity you can swap in an afternoon. Your standard positions, and a labelled record of your real decisions, are the things nobody else has — and they compound. Build the moat there. Rent the intelligence.</div>
<p>Two more, quickly. <strong>Structured outputs over prompt-and-regex</strong> — I constrain the model to return a typed shape, so there's no brittle parsing and the result drops straight into code. And <strong>don't let the agent decide everything</strong> — the fashionable design is "give the model tools and let it run." For something that gates legal risk, I want the consequential decision in code I can read, test, and point a lawyer at.</p>

<h2>If this were a two-week sprint</h2>
<p>Week one: sit with whoever clears the queue, watch a real review, and turn six months of past redlines into a real playbook and a real gold set. Week two: point First Pass at your actual inbox, measure it against your actual decisions, tune the gate until the false-clear rate is something you'd sign off on, and hand the playbook over so it keeps running after I've gone.</p>
<p>The build is the easy half. The handover is the point.</p>

<div class="foot">Jon Crump &nbsp;·&nbsp; jack@maiaa.ai &nbsp;·&nbsp; The engine, playbooks, sample contracts, eval harness and demo are all in the repo: github.com/crvmpmaiaa/first-pass (live demo: crvmpmaiaa.github.io/first-pass). Model: {m['model']}. Synthetic contracts; fictional counterparties.</div>
</body></html>"""

(ROOT / "writeup.html").write_text(HTML)
print("wrote writeup.html")
