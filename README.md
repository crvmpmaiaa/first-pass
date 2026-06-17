# first pass.

**An AI first read on the contract queue.** Built for PortSwigger's AI Pioneer task by Jon Crump.

---

## The problem, restated

The brief: a small legal team gets a steady stream of low-stakes, mostly-standard
commercial contracts — mutual NDAs, small order forms. 80% boilerplate. The
redlines are usually things they've seen before. But every contract still gets
read by a person, the queue is longer than the day, and quarter-end buries them.

The thing worth noticing: **this isn't a reading problem, it's a triage-and-drafting
problem.** The work is sorting a queue, checking each contract against positions the
team already holds in their heads, drafting the same edits again, and deciding what
genuinely needs a lawyer. That shape is exactly what an agent is good at.

So First Pass doesn't try to *replace* the lawyer. It does the first pass — and
hands a human the 20% that actually needs one.

## What it does — five steps

1. **Triage** — classify the document (mutual NDA / order form / other) and set a priority.
2. **Playbook check** — compare every clause against the team's *standard positions*
   (`playbooks/`), classifying each as `standard`, `acceptable`, or `escalate`.
3. **Redline** — draft the suggested edit for anything off-standard, based on the
   edits the team has made before.
4. **Escalation gate** — decide what a human must see. *This step is plain code, not
   a model guess:* if any clause is `escalate`, a human sees it. The model advises;
   the rule decides.
5. **Reply draft** — write the response email to the counterparty with the changes.

The playbook is plain-English YAML a lawyer can edit without touching code. That's
the point: the legal team owns the positions; the engine just applies them.

## Run it

```bash
pip install -r requirements.txt
cp .env.example .env        # add your ANTHROPIC_API_KEY

# one contract, readable output
python run.py contracts/nda-02-quillford.txt

# the full evaluation against the hand-labelled gold set
python eval/run_eval.py

# rebuild the offline demo from the latest run
python bake_demo.py         # writes demo/index.html
```

`demo/index.html` opens with a double-click — no server, no key — and shows real
engine output on the sample queue.

## How it's evaluated

I hand-labelled all 8 sample contracts *before* running the engine (`gold/gold_labels.yaml`),
then measured three things a legal team would actually care about:

- **Classification accuracy** — did it route the document correctly?
- **Escalation precision / recall** — did it catch the clauses that need a human,
  without crying wolf? A false alarm wastes a lawyer's time; a **false clear** — waving
  through something that should have been escalated — is the dangerous one, so the eval
  reports it separately and loudly.
- **Time per contract.**

Headline numbers and the honest limitations are in **`writeup.pdf`**.

## Layout

```
playbooks/      standard positions, in plain-English YAML (the legal team owns these)
contracts/      8 synthetic sample contracts (fictional counterparties)
gold/           hand-labelled ground truth for the eval
src/firstpass/  the engine: triage → review → escalation gate → reply
eval/           the evaluation harness
run.py          run one contract
bake_demo.py    build the offline demo from a run
demo/           the self-contained demo (open index.html)
```

## Honest scope

Synthetic contracts, two document types, a single legal team's positions. It is a
prototype to show the shape of the opportunity, not a finished product — see the
write-up for exactly where it would break and what I'd build next. The model defaults
to Claude Opus 4.8; `FIRSTPASS_MODEL` lets you trade cost for capability (there's an
opinion on that in the write-up too).
