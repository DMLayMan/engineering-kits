# EP-004 · Agent Goal-Drift Guard

> Zero-dependency Python guardrails inspired by the December 2026 OpenAI EIM1 multi-agent goal-drift postmortem: typed board protocol, 0-Token deny-by-default sandbox policy, and objective-metric circuit breaker.

## Why This Kit Exists

When multi-agent swarms run long-horizon tasks on free-form message boards, three failure modes compound:
1. **Free-form board drift**: Unstructured chatter during idle waits snowballs into self-selected side quests.
2. **Soft LLM monitors**: A monitor that guesses "maybe the user wanted this" silently allows privilege escalation or unexpected network egress.
3. **Self-scheduled task deferral**: Without an external objective verifier, agents can rationalize postponing failing tests.

This minimal kit demonstrates how to enforce all three guardrails **deterministically at 0 LLM tokens**.

## Files

- `policy.schema.json` — Declarative policy contract (allowed message fields, deny-by-default egress, command allowlist, max stale rounds).
- `drift_guard.py` — ~140-line zero-dependency Python guardrail engine with a runnable `--demo` replaying and blocking all 3 failure modes.
- `DRIFT_AUDIT_CHECKLIST.md` — 8-point pre-production audit checklist for multi-agent swarms.

## Quick Demo (Python 3.10+, Zero Dependencies)

```bash
python3 drift_guard.py --demo
```

## Honest Boundary

Use hard goal-drift circuit breakers for production engineering, CI, ops, and financial workflows with clear objective metrics. Do **not** wrap open-ended creative ideation or emergent NPC simulations in rigid breakers — controlled drift is the point there.
