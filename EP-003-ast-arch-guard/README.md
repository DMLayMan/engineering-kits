# AST Architecture Guard + Baseline Ratchet Starter

> A zero-dependency Python AST import-boundary scanner with a **`baseline.json` ratchet**: keep legacy debt tracked without halting delivery, while blocking **every newly introduced architectural boundary violation** at CI / pre-commit time.

## What Is Inside

```text
EP-003-ast-arch-guard/
├── README.md
├── arch_rules.json     # Declarative layered import boundary rules
└── arch_guard.py       # Zero-dependency Python AST scanner + baseline.json ratchet CLI
```

## Quick Demo (Python 3.10+, Zero Dependencies)

```bash
# Runs an end-to-end simulation in a temporary project:
# 1. Captures 1 legacy violation into baseline.json (passes cleanly)
# 2. Simulates an AI-generated PR adding a new domain -> infra import
# 3. Proves the ratchet blocks the new violation while ignoring legacy debt
python3 arch_guard.py --demo
```

## Run Against Your Own Python Repo

```bash
# Capture existing debt once into baseline.json
python3 arch_guard.py --root ./src --rules arch_rules.json --baseline baseline.json --update-baseline

# Enforce zero new architectural violations in CI or pre-commit
python3 arch_guard.py --root ./src --rules arch_rules.json --baseline baseline.json
```
