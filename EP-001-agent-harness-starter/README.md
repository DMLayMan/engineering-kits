# Production Agent Harness Starter (Minimal State Contract & Blind Eval)

> A zero-dependency reference starter for eliminating the three most common production Multi-Agent failures: **infinite ping-pong loops**, **dual-write state corruption**, and **self-graded evaluation inflation**.

## What Is Inside

```text
EP-001-agent-harness-starter/
├── README.md
├── PRODUCTION_CHECKLIST.md   # 8-point pre-flight gate before shipping any agent loop
├── state.schema.json         # Single-writer orthogonal state contract (JSON Schema)
├── cas_state_store.py        # Atomic Compare-And-Swap (CAS) state lock + input fingerprint check
└── blind_eval_runner.py      # Offline Ground-Truth blind recall/precision scorer (zero leakage)
```

## Quick Demo (Python 3.10+, Zero Dependencies)

```bash
# 1. Verify atomic CAS state transitions & stale-revision rejection
python3 cas_state_store.py --demo

# 2. Run a blind Ground-Truth evaluation without leaking answers to the agent prompt
python3 blind_eval_runner.py --demo
```

## Three Core Architectural Rules

1. **Sink Deterministic Work to 0-Token Scripts**: Hash diffs, metric thresholds, schema validation, and SQL/API joins belong in deterministic code—never inside an LLM prompt.
2. **Single-Writer CAS State Contract**: Subagents return structured proposals; only the orchestrator mutates `state.json` via monotonic `revision` Compare-And-Swap, invalidating stale approvals whenever `input_fingerprint` changes.
3. **Blind Ground-Truth Isolation**: Never ask an agent to grade its own prose without an external anchor. Keep Ground-Truth fixtures outside the agent's readable workspace and score structured JSON headers deterministically.
