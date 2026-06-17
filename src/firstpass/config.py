"""Configuration and playbook loading."""

from __future__ import annotations

import os
from pathlib import Path

import yaml

# Default to the most capable model. Override with FIRSTPASS_MODEL=claude-haiku-4-5
# etc. to explore the cost/quality trade-off (see the write-up for the opinion on this).
MODEL = os.environ.get("FIRSTPASS_MODEL", "claude-opus-4-8")

ROOT = Path(__file__).resolve().parents[2]
PLAYBOOK_DIR = ROOT / "playbooks"
CONTRACT_DIR = ROOT / "contracts"
GOLD_FILE = ROOT / "gold" / "gold_labels.yaml"

# doc_type -> playbook filename stem
PLAYBOOK_FOR = {
    "mutual_nda": "mutual_nda",
    "order_form": "order_form",
}


def load_playbook(doc_type: str) -> dict:
    """Load the playbook for a document type. Returns {} if we have no playbook."""
    stem = PLAYBOOK_FOR.get(doc_type)
    if not stem:
        return {}
    return yaml.safe_load((PLAYBOOK_DIR / f"{stem}.yaml").read_text())


def known_position_ids(playbook: dict) -> set[str]:
    return {p["id"] for p in playbook.get("positions", [])}
