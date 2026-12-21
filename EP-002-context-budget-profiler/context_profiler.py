#!/usr/bin/env python3
"""Zero-dependency Context Budget Profiler & Lost-in-the-Middle Risk Auditor."""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from typing import Any, Dict, List


def estimate_tokens(text: str) -> int:
    """Fast deterministic token estimator (handles mixed English & CJK cleanly)."""
    if not text:
        return 0
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    other = len(text) - cjk
    return max(1, math.ceil(cjk * 1.4 + other / 3.8))


@dataclass(frozen=True)
class ContextSlot:
    name: str
    content: str
    kind: str  # "constraint" | "evidence" | "history" | "noise"
    max_tokens: int


def audit_context_layout(slots: List[ContextSlot], effective_budget: int = 32000) -> Dict[str, Any]:
    """Audit token utilization, signal-to-noise ratio, and middle-zone rule dilution."""
    totals = [estimate_tokens(s.content) for s in slots]
    grand_total = sum(totals)
    warnings: List[str] = []
    slot_reports: List[Dict[str, Any]] = []

    cursor = 0
    noise_tokens = 0
    for slot, tok in zip(slots, totals):
        start_pct = (cursor / grand_total) if grand_total > 0 else 0.0
        end_pct = ((cursor + tok) / grand_total) if grand_total > 0 else 0.0
        mid_pct = (start_pct + end_pct) / 2.0
        cursor += tok

        over_slot_cap = tok > slot.max_tokens
        if over_slot_cap:
            warnings.append(
                f"Slot '{slot.name}' exceeded cap: {tok} > {slot.max_tokens} tokens."
            )

        # Lost-in-the-Middle check: hard constraints placed in the 25%-75% attention valley
        middle_risk = slot.kind == "constraint" and grand_total >= 4000 and (0.25 <= mid_pct <= 0.75)
        if middle_risk:
            warnings.append(
                f"Lost-in-the-Middle risk: constraint slot '{slot.name}' sits at "
                f"{mid_pct * 100:.1f}% depth; anchor it at prompt head or tail."
            )

        if slot.kind == "noise":
            noise_tokens += tok

        slot_reports.append(
            {
                "name": slot.name,
                "kind": slot.kind,
                "tokens": tok,
                "max_tokens": slot.max_tokens,
                "position_pct": f"{start_pct * 100:.1f}%-{end_pct * 100:.1f}%",
                "over_cap": over_slot_cap,
                "middle_valley_risk": middle_risk,
            }
        )

    if grand_total > effective_budget:
        warnings.append(
            f"Total context ({grand_total} tokens) exceeds effective reasoning budget ({effective_budget})."
        )

    snr_pct = round(((grand_total - noise_tokens) / grand_total) * 100, 1) if grand_total > 0 else 100.0
    if snr_pct < 75.0:
        warnings.append(f"Low Signal-to-Noise Ratio ({snr_pct}%): pre-filter raw logs/boilerplate via 0-token scripts.")

    return {
        "total_tokens": grand_total,
        "effective_budget": effective_budget,
        "signal_to_noise_pct": snr_pct,
        "passed": len(warnings) == 0,
        "warnings": warnings,
        "slots": slot_reports,
    }


def _run_demo() -> None:
    bad_slots = [
        ContextSlot("system_intro", "You are a senior backend engineer. " * 40, "constraint", max_tokens=2000),
        ContextSlot("raw_ci_logs", "INFO 2026-12-21 heartbeat ok pool=12\n" * 650, "noise", max_tokens=1500),
        ContextSlot(
            "buried_billing_rule",
            "CRITICAL: Never mutate settled ledger rows; always emit compensating reversal entries.",
            "constraint",
            max_tokens=500,
        ),
        ContextSlot("dumped_docs", "Legacy architecture note paragraph. " * 700, "evidence", max_tokens=4000),
    ]
    print("=== [1] Naive Full-Dump Layout (Expected Warnings) ===")
    print(json.dumps(audit_context_layout(bad_slots, effective_budget=8000), ensure_ascii=False, indent=2))

    clean_slots = [
        ContextSlot(
            "anchored_rules_head",
            "CRITICAL: Never mutate settled ledger rows; always emit compensating reversal entries.",
            "constraint",
            max_tokens=1000,
        ),
        ContextSlot("filtered_error_excerpt", "ERROR invoice_id=4821 duplicate settlement attempt\n" * 12, "evidence", max_tokens=1500),
        ContextSlot("structured_state_json", json.dumps({"stage": "FIX", "open_files": ["ledger.py"]}), "history", max_tokens=1000),
        ContextSlot("output_contract_tail", "Return JSON header with modified_files and root_cause.", "constraint", max_tokens=500),
    ]
    print("\n=== [2] Edge-Anchored Progressive Layout (Clean Pass) ===")
    print(json.dumps(audit_context_layout(clean_slots, effective_budget=8000), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Audit LLM context token budgets and Lost-in-the-Middle risk.")
    parser.add_argument("--demo", action="store_true", help="Run built-in before/after comparison demo")
    args = parser.parse_args()
    if args.demo:
        _run_demo()
    else:
        parser.print_help()
