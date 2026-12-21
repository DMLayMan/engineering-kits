# Context Budget Profiler & Lost-in-the-Middle Auditor

> A zero-dependency Python reference kit for diagnosing **Context Window dilution**, catching **Lost-in-the-Middle** rule placement risks, and enforcing hard token budgets before calling an LLM.

## What Is Inside

```text
EP-002-context-budget-profiler/
├── README.md
├── CONTEXT_CHECKLIST.md     # 8-point Context Engineering checklist for production agents
└── context_profiler.py      # Token budget allocator + middle-zone constraint risk auditor
```

## Quick Demo (Python 3.10+, Zero Dependencies)

```bash
python3 context_profiler.py --demo
```

## Core First-Principles Rules

1. **Nominal Window != Effective Reasoning Resolution**: Softmax normalization spreads attention weight thinner as irrelevant tokens grow; keep active reasoning payloads concise and high-signal.
2. **Anchor Hard Constraints at the Edges**: Place non-negotiable rules and output contracts at the **head** (System Prefix) and **tail** (Immediate Turn Footer), never buried in the 25%–75% middle valley.
3. **Progressive Disclosure Over Full-Dump**: Pass compact indexes and line-level pointers first; fetch full file bodies only on demand within a hard per-slot token budget.
