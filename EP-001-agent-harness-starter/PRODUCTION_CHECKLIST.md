# Production Multi-Agent Pre-Launch Checklist (8 Gates)

Before allowing any AI Agent workflow to run unattended or mutate production/team state, verify all 8 items:

- [ ] **1. Zero `@mention` Ping-Pong**: Replace free-form peer-to-peer agent chat loops with a deterministic DAG or sequential handoff pipeline (`Step A -> Artifact -> Step B`).
- [ ] **2. 0-Token Deterministic Sink**: Move all math, date comparisons, hash checks, schema validation, and metric thresholds out of prompts and into deterministic scripts.
- [ ] **3. Hard Step & Cost Circuit Breaker**: Enforce both a per-run max step ceiling (e.g., `<= 12 steps`) and a hard USD/token budget cap before calling any model API.
- [ ] **4. Single-Writer CAS State Lock**: Never let parallel workers overwrite shared state freely; require monotonic `revision` Compare-And-Swap updates.
- [ ] **5. Input Fingerprint Invalidation**: Bind verification results to the SHA-256 hash of scoped inputs so new edits automatically invalidate stale "passed" badges.
- [ ] **6. Orthogonal Status Dimensions**: Separate `code_merged`, `tests_exit_zero`, `live_env_verified`, and `business_outcome_proven`—never collapse them into a fake `95% complete` bar.
- [ ] **7. Blind Ground-Truth Evaluation**: Benchmark prompt/model changes against isolated historical Ground Truth (e.g., real merged PRs or resolved tickets) hidden from the agent's prompt.
- [ ] **8. Human Gate on Irreversible Mutations**: Require explicit human sign-off before external publishing, billing changes, destructive DB writes, or production rollouts.
