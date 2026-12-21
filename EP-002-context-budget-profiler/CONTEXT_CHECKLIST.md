# Production Context Engineering Checklist (8 Gates)

Before dumping another 50k tokens into an LLM prompt, audit your context pipeline against these 8 gates:

- [ ] **1. Hard Per-Slot Token Budget**: Cap every context slot explicitly (e.g., `system <= 15%`, `retrieved_evidence <= 45%`, `conversation_history <= 25%`, `reserve_output >= 15%`).
- [ ] **2. Edge-Anchor Non-Negotiable Rules**: Never bury critical invariants, schema contracts, or refusal rules inside the 25%–75% middle region of a long prompt.
- [ ] **3. Strip Raw Log & Diff Noise**: Pre-filter stack traces, duplicate log lines, and minified lockfiles with 0-token scripts before injecting anything into context.
- [ ] **4. Index First, Read on Demand (Progressive Disclosure)**: Give the model a compact table of contents or symbol map first instead of dumping 40 full files upfront.
- [ ] **5. Measure Signal-to-Noise Ratio (SNR)**: Track what percentage of injected tokens are actually referenced in tool calls or citations; prune unused boilerplate aggressively.
- [ ] **6. Compact by Structured State, Not Lossy Prose**: When history grows long, replace raw multi-turn transcripts with a deterministic JSON state snapshot + open checklist.
- [ ] **7. Isolate Subtask Contexts**: Run noisy exploration (repo grep, log mining) in an isolated subagent so raw search chatter never pollutes the main reasoning context.
- [ ] **8. Benchmark Effective Resolution on Real Tasks**: Test whether adding more context actually improves task accuracy (Recall / Pass@1) instead of assuming "bigger window = smarter model".
