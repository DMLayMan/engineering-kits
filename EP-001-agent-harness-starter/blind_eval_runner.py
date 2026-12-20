#!/usr/bin/env python3
"""Blind Ground-Truth Evaluator: Keeps ground truth isolated from agent context."""

from __future__ import annotations

import argparse
import json
from typing import Dict, Iterable, Set


def score_prediction(predicted_items: Iterable[str], ground_truth_items: Iterable[str]) -> Dict[str, float]:
    pred: Set[str] = {p.strip() for p in predicted_items if p.strip()}
    truth: Set[str] = {t.strip() for t in ground_truth_items if t.strip()}

    if not truth:
        raise ValueError("Ground truth set must not be empty.")

    hits = pred & truth
    recall = len(hits) / len(truth)
    precision = len(hits) / len(pred) if pred else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    return {
        "ground_truth_count": len(truth),
        "predicted_count": len(pred),
        "hit_count": len(hits),
        "recall": round(recall, 4),
        "precision": round(precision, 4),
        "f1": round(f1, 4),
    }


def _run_demo() -> None:
    # Ground truth lives strictly on the control plane, NEVER injected into the agent prompt.
    isolated_ground_truth = [
        "src/billing/invoice.py",
        "src/billing/ledger.py",
        "src/api/webhook_handler.py",
    ]
    # Structured header parsed deterministically from the blind review agent's output:
    agent_structured_prediction = [
        "src/billing/invoice.py",
        "src/billing/ledger.py",
        "src/utils/logger.py",
    ]
    metrics = score_prediction(agent_structured_prediction, isolated_ground_truth)
    print("[Blind Eval Result]", json.dumps(metrics, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    if args.demo:
        _run_demo()
