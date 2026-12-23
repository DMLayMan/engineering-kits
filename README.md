# Engineering Kits · @DMLayMan

> **Evidence-Led Builder** — Zero-dependency reference kits, production checklists, and deterministic tooling extracted from real engineering breakdowns.
>
> Every episode ships one concrete, runnable takeaway (no fluff, no vaporware).

## Kit Index

| Episode | Kit | What Problem It Solves |
| :--- | :--- | :--- |
| `EP-001` | [Production Agent Harness Starter (Minimal State Contract & Blind Eval)](./EP-001-agent-harness-starter/) | A zero-dependency reference starter for eliminating the three most common production Multi-Agent failures: **infinite ping-pong loops**, **dual-write state corruption**, and **self-graded evaluation inflation**. |
| `EP-002` | [Context Budget Profiler & Lost-in-the-Middle Auditor](./EP-002-context-budget-profiler/) | A zero-dependency Python reference kit for diagnosing **Context Window dilution**, catching **Lost-in-the-Middle** rule placement risks, and enforcing hard token budgets before calling an LLM. |
| `EP-003` | [AST Architecture Guard + Baseline Ratchet Starter](./EP-003-ast-arch-guard/) | A zero-dependency Python AST import-boundary scanner with a **`baseline.json` ratchet**: keep legacy debt tracked without halting delivery, while blocking **every newly introduced architectural boundary violation** at CI / pre-commit time. |
| `EP-004` | [EP-004 · Agent Goal-Drift Guard](./EP-004-agent-drift-guard/) | Zero-dependency Python guardrails inspired by the December 2026 OpenAI EIM1 multi-agent goal-drift postmortem: typed board protocol, 0-Token deny-by-default sandbox policy, and objective-metric circuit breaker. |

## Quick Start

```bash
git clone https://github.com/DMLayMan/engineering-kits.git
cd engineering-kits
# Enter any EP-XXX-* directory and follow its README.md
```

## License

MIT — feel free to adapt these templates and checklists for your own production systems.
