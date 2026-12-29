# Development Cadence — Safdo Shield AI

This document describes how Safdo Shield AI is developed and published to GitHub during the competition and the weeks after it. All times are Europe/Stockholm (CET).

## Release cadence and versions

Each built version is published on its own, in order. Every publish is a fast-forward update of `main` to the tagged commit, followed by the tag itself. History is never rewritten and nothing is force-pushed.

| Version | Commit | Planned publish (CET) | Main content |
|---|---|---|---|
| v0.1.0 | ffb26a7 | Tue 29 Dec 2026 (published) | Sessions 1–2 baseline control plane |
| v0.2.0 | 32e1e91 | Tue 29 Dec 2026, evening | Security hardening: API token auth, owner PIN, approval binding, signed checkpoints, DLP, injection detector |
| v0.3.0 | f1701dd | Tue 29 Dec 2026, late evening | Guardian plugin architecture, asset registry, policy decision point, kill switch |
| v0.4.0 | 51b0412 | Wed 30 Dec 2026, morning session | 12-view Control Centre, 10 synthetic demo scenarios, free host pack |
| v0.5.0 | 8e63f62 | Wed 30 Dec 2026, evening | Static judge demo (recorded replay) and Safdo Shield AI rebrand |
| v1.0.0 | 4d268ce | Wed 30 Dec 2026, later evening | Submission candidate: docs, diagrams, demo script, pitch deck |

After v1.0.0, work continues as small, real improvements: the missed red-team case, more tests, documentation accuracy, UI polish, the judge-demo replay and accessibility.

## Submission freeze

- When the v1.0.x submission state is final, and before 4 Jan 2027, it is tagged `submission-2027-01-04`.
- After the submission deadline (4 Jan 2027), the submitted judge-demo files are not modified, so judges see exactly what was submitted: `docs/index.html`, `docs/recorded_demo_replay.json` and the pitch deck files.
- Later work goes only to other code, tests and documentation.

## Windows

- Evenings on weekdays, longer sessions on weekends and holidays.
- Wednesday 30 Dec 2026 also has a short early-morning session.
- On weekends and holidays there is a quiet break overnight (01:00–07:00), and publishes are spaced at least 90 minutes apart.
- The intensive phase runs until Sunday 3 Jan 2027. From Monday 4 Jan 2027 until Sunday 31 Jan 2027, development continues at a steady pace. After 31 Jan 2027 the automated cadence stops until the next plan is agreed.

## Quality gates

Every publish must pass all of these checks first; release tags are checked in a clean detached worktree:

1. `pytest`: all tests pass, none fail and none are skipped, and the test count does not drop.
2. `ruff`: no lint errors.
3. `bandit`: no high-severity findings.
4. Secret scan: no credentials, keys or tokens.
5. Brand-isolation scan.
6. Repository path check: no private files, keys or databases.

If any gate fails, the change stays local on its branch and the reason is logged. Tests are never removed or skipped to make a gate pass.

## Honesty rules

- Every commit contains a real, meaningful change. No empty, placeholder or timestamp-only commits.
- Commit timestamps are never altered, and history is never rewritten or force-pushed.
- Reported metrics are measured from real runs and stated with their sample size (for example, 44/45 red-team cases blocked).
- Capabilities are labelled honestly: `IMPLEMENTED AND TESTED`, `IMPLEMENTED BUT NOT FULLY VALIDATED`, `SIMULATED` or `PLANNED`.
- External connectors are simulated and labelled as simulated.
- AI-assisted commits say so in the commit message, for example `[AI-assisted (local qwen2.5-coder)]`.
- Each change is recorded in `docs/journal/<date>.md` and `CHANGELOG.md`.
