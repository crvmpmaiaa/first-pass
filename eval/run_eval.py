#!/usr/bin/env python3
"""Evaluate First Pass against the hand-labelled gold set.

Runs the pipeline over every contract, then scores it on three things that
actually matter to a legal team:

  1. Classification accuracy  — did it route the document correctly?
  2. Escalation detection     — precision / recall / F1 on the clauses that
                                genuinely need a human (the playbook "escalate" band).
  3. False clears             — the dangerous error: a contract the engine waved
                                through that should have gone to a human. Reported
                                separately and loudly, because in legal this is the
                                error that bites.

Writes:
  results/results.json  — full per-contract output (also feeds the demo)
  results/metrics.json  — the scores below
"""

import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from firstpass import config, engine  # noqa: E402
from firstpass.models import Assessment  # noqa: E402

RESULTS_DIR = ROOT / "results"


def engine_escalations(result) -> set[str]:
    return {
        f.position_id for f in result.review.findings
        if f.assessment == Assessment.escalate
    }


def main():
    gold = yaml.safe_load(config.GOLD_FILE.read_text())
    RESULTS_DIR.mkdir(exist_ok=True)

    results_out = []
    # classification
    doc_correct = 0
    # clause-level escalation detection (micro-averaged)
    tp = fp = fn = 0
    # contract-level triage
    triage_correct = 0
    false_clears = []   # gold says escalate, engine cleared — the dangerous error
    false_alarms = []   # gold says clear, engine escalated
    over_escalated_acceptable = []  # engine escalated an item that is only "acceptable"

    print(f"\nRunning First Pass over {len(gold)} contracts with {config.MODEL}...\n")

    for entry in gold:
        fname = entry["file"]
        text = (config.CONTRACT_DIR / fname).read_text()
        result = engine.run(text, filename=fname)
        results_out.append(result.to_dict())

        # 1. classification
        predicted_type = result.triage.doc_type.value
        if predicted_type == entry["doc_type"]:
            doc_correct += 1

        # 2. escalation detection (clause level)
        expected = set(entry["expected_escalations"])
        got = engine_escalations(result)
        acceptable = set(entry.get("expected_acceptable", []))

        tp += len(expected & got)
        fn += len(expected - got)
        these_fp = got - expected
        fp += len(these_fp)
        for pid in these_fp:
            if pid in acceptable:
                over_escalated_acceptable.append((fname, pid))

        # 3. contract-level triage
        gold_escalate = entry["should_escalate"]
        if result.escalate == gold_escalate:
            triage_correct += 1
        elif gold_escalate and not result.escalate:
            false_clears.append((fname, sorted(expected - got)))
        elif not gold_escalate and result.escalate:
            false_alarms.append((fname, sorted(got)))

        gate = "ESCALATE" if result.escalate else "clear   "
        flag = "" if (result.escalate == gold_escalate) else "   <-- MISMATCH"
        print(f"  {fname:24s} {predicted_type:11s} {gate} ({result.seconds:4.1f}s){flag}")

    n = len(gold)
    precision = tp / (tp + fp) if (tp + fp) else 1.0
    recall = tp / (tp + fn) if (tp + fn) else 1.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    avg_secs = sum(r["seconds"] for r in results_out) / n

    metrics = {
        "model": config.MODEL,
        "contracts": n,
        "classification_accuracy": round(doc_correct / n, 3),
        "escalation_precision": round(precision, 3),
        "escalation_recall": round(recall, 3),
        "escalation_f1": round(f1, 3),
        "escalations_true_positive": tp,
        "escalations_false_positive": fp,
        "escalations_false_negative": fn,
        "triage_accuracy": round(triage_correct / n, 3),
        "false_clears": false_clears,
        "false_alarms": false_alarms,
        "over_escalated_acceptable": over_escalated_acceptable,
        "avg_seconds_per_contract": round(avg_secs, 1),
    }

    (RESULTS_DIR / "results.json").write_text(json.dumps(results_out, indent=2))
    (RESULTS_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2))

    print("\n" + "=" * 60)
    print(f"  Classification accuracy : {metrics['classification_accuracy']:.0%}")
    print(f"  Escalation precision    : {metrics['escalation_precision']:.0%}  "
          f"(TP={tp}  FP={fp})")
    print(f"  Escalation recall       : {metrics['escalation_recall']:.0%}  "
          f"(TP={tp}  FN={fn})")
    print(f"  Escalation F1           : {metrics['escalation_f1']:.2f}")
    print(f"  Triage accuracy         : {metrics['triage_accuracy']:.0%}")
    print(f"  FALSE CLEARS (danger)   : {len(false_clears)}  {false_clears or ''}")
    print(f"  False alarms            : {len(false_alarms)}  {false_alarms or ''}")
    print(f"  Avg time per contract   : {metrics['avg_seconds_per_contract']}s")
    print("=" * 60)
    print(f"\n  wrote results/results.json and results/metrics.json\n")


if __name__ == "__main__":
    main()
