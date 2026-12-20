#!/usr/bin/env python3
"""Minimal Single-Writer Compare-And-Swap (CAS) State Store for Agent Harnesses."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict


class StaleRevisionError(RuntimeError):
    """Raised when a concurrent worker attempts to overwrite a newer state revision."""


class CircuitBreakerTrippedError(RuntimeError):
    """Raised when token/cost budget or step ceiling is exceeded."""


def compute_input_fingerprint(payload: Dict[str, Any]) -> str:
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()[:16]


class CasStateStore:
    def __init__(self, state_path: Path) -> None:
        self.state_path = state_path

    def init_task(self, task_id: str, scoped_input: Dict[str, Any], max_budget_usd: float = 2.0) -> Dict[str, Any]:
        state = {
            "task_id": task_id,
            "revision": 1,
            "input_fingerprint": compute_input_fingerprint(scoped_input),
            "execution_stage": "INTAKE",
            "budget_used_usd": 0.0,
            "max_budget_usd": max_budget_usd,
            "evidence_gates": {
                "unit_tests_exit_zero": False,
                "schema_contract_valid": False,
                "blind_eval_recall": None,
                "human_approved": False,
            },
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        self._atomic_write(state)
        return state

    def read(self) -> Dict[str, Any]:
        return json.loads(self.state_path.read_text(encoding="utf-8"))

    def cas_update(
        self,
        expected_revision: int,
        current_scoped_input: Dict[str, Any],
        mutator: Callable[[Dict[str, Any]], None],
    ) -> Dict[str, Any]:
        current = self.read()
        if current["revision"] != expected_revision:
            raise StaleRevisionError(
                f"CAS conflict: expected rev={expected_revision}, actual rev={current['revision']}"
            )

        live_fp = compute_input_fingerprint(current_scoped_input)
        if live_fp != current["input_fingerprint"]:
            # Input drifted: reset downstream verification gates automatically
            current["input_fingerprint"] = live_fp
            current["evidence_gates"]["unit_tests_exit_zero"] = False
            current["evidence_gates"]["human_approved"] = False

        mutator(current)

        if current["budget_used_usd"] > current["max_budget_usd"]:
            current["execution_stage"] = "HALTED_CIRCUIT_BREAKER"
            current["revision"] += 1
            current["updated_at"] = datetime.now(timezone.utc).isoformat()
            self._atomic_write(current)
            raise CircuitBreakerTrippedError(
                f"Budget exceeded: ${current['budget_used_usd']:.2f} > ${current['max_budget_usd']:.2f}"
            )

        current["revision"] += 1
        current["updated_at"] = datetime.now(timezone.utc).isoformat()
        self._atomic_write(current)
        return current

    def _atomic_write(self, data: Dict[str, Any]) -> None:
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(dir=str(self.state_path.parent), suffix=".tmp")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            os.replace(tmp_name, self.state_path)
        finally:
            if os.path.exists(tmp_name):
                os.unlink(tmp_name)


def _run_demo() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        store = CasStateStore(Path(tmp) / "state.json")
        inp = {"spec": "v1", "target_module": "billing"}
        s1 = store.init_task("TASK-101", inp, max_budget_usd=1.50)
        print(f"[1] Initialized rev={s1['revision']} fp={s1['input_fingerprint']}")

        s2 = store.cas_update(
            expected_revision=1,
            current_scoped_input=inp,
            mutator=lambda s: (
                s.update({"execution_stage": "DETERMINISTIC_CHECK_PASSED", "budget_used_usd": 0.42}),
                s["evidence_gates"].update({"unit_tests_exit_zero": True, "schema_contract_valid": True}),
            ),
        )
        print(f"[2] Updated to stage={s2['execution_stage']} rev={s2['revision']}")

        try:
            store.cas_update(expected_revision=1, current_scoped_input=inp, mutator=lambda s: None)
        except StaleRevisionError as exc:
            print(f"[3] Concurrent stale-writer blocked as expected: {exc}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    args = parser.parse_args()
    if args.demo:
        _run_demo()
