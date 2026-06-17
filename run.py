#!/usr/bin/env python3
"""Run First Pass on a single contract and print the result.

Usage:
    python run.py contracts/nda-02-quillford.txt
    python run.py contracts/nda-02-quillford.txt --json
"""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from firstpass import engine  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("contract", help="path to a contract text file")
    ap.add_argument("--json", action="store_true", help="emit raw JSON")
    args = ap.parse_args()

    text = Path(args.contract).read_text()
    result = engine.run(text, filename=Path(args.contract).name)

    if args.json:
        print(json.dumps(result.to_dict(), indent=2))
        return

    r = result
    print(f"\n  {r.file}   ({r.model}, {r.seconds:.1f}s)")
    print(f"  type: {r.triage.doc_type.value}   counterparty: {r.triage.counterparty}"
          f"   priority: {r.triage.priority}")
    gate = "ESCALATE TO HUMAN" if r.escalate else "SAFE TO AUTO-CLEAR"
    print(f"  decision: {gate}\n")
    print(f"  {r.review.summary}\n")
    for f in r.review.findings:
        mark = {"standard": "  ok ", "acceptable": " ~ ", "escalate": " !! "}.get(f.assessment.value, " ? ")
        print(f"  [{mark}] {f.title}  ({f.position_id} / {f.assessment.value})")
        print(f"        {f.rationale}")
        if f.suggested_redline:
            print(f"        redline: {f.suggested_redline}")
    print("\n  --- draft reply ---")
    print("  " + r.reply.replace("\n", "\n  "))
    print()


if __name__ == "__main__":
    main()
