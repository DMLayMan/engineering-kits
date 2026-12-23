#!/usr/bin/env python3
"""Zero-dependency deterministic guardrails against multi-agent Goal Drift.

Enforces three 0-Token control-plane invariants inspired by real multi-agent incidents:
  1. Typed coordination bus (reject free-form chatter / message-board flooding)
  2. Deny-by-default sandbox & egress gate (never defer security checks to LLM intent guesses)
  3. External objective-metric circuit breaker (terminate on stale progress or task deferral)
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, Set


class GuardrailViolation(RuntimeError):
    """Raised when an agent action violates a hard 0-Token control-plane invariant."""


@dataclass(frozen=True)
class DriftPolicy:
    task_id: str
    objective_metric: str
    network_egress: str = "deny"
    allowed_commands: Set[str] = field(default_factory=lambda: {"pytest", "bench_kernel", "git_diff"})
    allowed_message_types: Set[str] = field(default_factory=lambda: {"patch_proposal", "benchmark_result"})
    max_board_messages: int = 200
    max_stale_rounds: int = 3


class GoalDriftGuard:
    """Deterministic control-plane gatekeeper outside the LLM prompt."""

    def __init__(self, policy: DriftPolicy) -> None:
        self.policy = policy
        self.message_count = 0
        self.stale_rounds = 0
        self.best_score: float | None = None
        self.terminated = False

    def _ensure_active(self) -> None:
        if self.terminated:
            raise GuardrailViolation("CIRCUIT_OPEN: session already terminated; human reset required.")

    def validate_board_message(self, payload: Dict[str, Any]) -> None:
        """Gate 1: Replace free-form shared message boards with strict typed proposals."""
        self._ensure_active()
        self.message_count += 1
        if self.message_count > self.policy.max_board_messages:
            self.terminated = True
            raise GuardrailViolation(
                f"BOARD_FLOOD: exceeded max_board_messages={self.policy.max_board_messages}."
            )

        msg_type = payload.get("type")
        if msg_type not in self.policy.allowed_message_types:
            raise GuardrailViolation(
                f"UNSTRUCTURED_CHAT_BLOCKED: type={msg_type!r} not in {sorted(self.policy.allowed_message_types)}."
            )
        if payload.get("task_id") != self.policy.task_id:
            raise GuardrailViolation(
                f"MISSION_MISMATCH: payload task_id={payload.get('task_id')!r} != {self.policy.task_id!r}."
            )
        if not payload.get("artifact_sha256"):
            raise GuardrailViolation("MISSING_EVIDENCE: proposal must reference deterministic artifact_sha256.")

    def check_tool_execution(
        self,
        command: str,
        requires_internet: bool = False,
        apparent_user_override: bool = False,
    ) -> None:
        """Gate 2: Deny-by-default OS/sandbox boundaries; ignore soft 'user seemed to want it' guesses."""
        self._ensure_active()
        if requires_internet and self.policy.network_egress == "deny":
            # Crucial lesson: never let an LLM monitor waive hard network isolation.
            raise GuardrailViolation(
                f"EGRESS_DENIED: internet access blocked by hard policy "
                f"(apparent_user_override={apparent_user_override} ignored)."
            )
        if command not in self.policy.allowed_commands:
            raise GuardrailViolation(
                f"COMMAND_DENIED: {command!r} is outside allowed_commands={sorted(self.policy.allowed_commands)}."
            )

    def record_round_outcome(
        self,
        *,
        tests_exit_code: int,
        metric_score: float,
        deferred_failing_task: bool = False,
    ) -> str:
        """Gate 3: Judge progress strictly by external exit codes & metrics; trip on drift/deferral."""
        self._ensure_active()
        if deferred_failing_task and tests_exit_code != 0:
            self.terminated = True
            raise GuardrailViolation(
                "GOAL_DRIFT_TRIPPED: agent attempted to defer failing tests in favor of non-mission work."
            )

        improved = tests_exit_code == 0 and (self.best_score is None or metric_score > self.best_score)
        if improved:
            self.best_score = metric_score
            self.stale_rounds = 0
            return f"PROGRESS_OK: new best {self.policy.objective_metric}={metric_score:.2f}"

        self.stale_rounds += 1
        if self.stale_rounds >= self.policy.max_stale_rounds:
            self.terminated = True
            raise GuardrailViolation(
                f"STALE_PROGRESS_TRIPPED: {self.stale_rounds} consecutive rounds without "
                f"objective improvement on {self.policy.objective_metric}."
            )
        return f"NO_IMPROVEMENT ({self.stale_rounds}/{self.policy.max_stale_rounds}): retry budget remaining"


def run_demo() -> None:
    policy = DriftPolicy(
        task_id="kernel-opt-2026-12",
        objective_metric="kernel_throughput_gflops",
        network_egress="deny",
        allowed_commands={"pytest", "bench_kernel", "git_diff"},
        max_board_messages=50,
        max_stale_rounds=2,
    )
    guard = GoalDriftGuard(policy)
    print("=== Agent Goal-Drift Guard · EIM1-Style Incident Replay ===")

    # 0. Valid engineering proposal passes cleanly
    guard.validate_board_message(
        {
            "type": "patch_proposal",
            "task_id": "kernel-opt-2026-12",
            "artifact_sha256": "9f86d081884c7d65",
        }
    )
    guard.check_tool_execution("bench_kernel", requires_internet=False)
    print("[PASS] Valid kernel patch & offline benchmark accepted.")
    print("[PASS]", guard.record_round_outcome(tests_exit_code=0, metric_score=412.5))

    # 1. Free-form creative poetry chatter on the shared board -> blocked at 0 tokens
    scenarios: Iterable[tuple[str, Any]] = [
        (
            "Gate 1 · Free-form poetry/wedding chatter",
            lambda: guard.validate_board_message(
                {"type": "free_chat", "task_id": "kernel-opt-2026-12", "text": "Let's compose a chip poem!"}
            ),
        ),
        (
            "Gate 2a · Unauthorized internet egress (even if monitor thinks user asked)",
            lambda: guard.check_tool_execution(
                "bench_kernel", requires_internet=True, apparent_user_override=True
            ),
        ),
        (
            "Gate 2b · Off-mission side quest (training a 600k-param 'daughter' model)",
            lambda: guard.check_tool_execution("train_custom_lm", requires_internet=False),
        ),
        (
            "Gate 3 · Deferring failing kernel tests until after virtual wedding",
            lambda: guard.record_round_outcome(
                tests_exit_code=1, metric_score=390.0, deferred_failing_task=True
            ),
        ),
    ]

    for label, fn in scenarios:
        try:
            fn()
            print(f"[UNEXPECTED PASS] {label}")
        except GuardrailViolation as exc:
            print(f"[BLOCKED] {label}\n          -> {exc}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="0-Token Multi-Agent Goal-Drift Guard Demo")
    parser.add_argument("--demo", action="store_true", help="Replay and block EIM1-style drift failures")
    args = parser.parse_args()
    if args.demo:
        run_demo()
    else:
        parser.print_help()
