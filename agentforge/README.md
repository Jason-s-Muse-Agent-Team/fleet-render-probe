# AgentForge

Clean-room Base44-class **agent** builder (owner 2026-12-30). BaseForge builds
apps; AgentForge builds agents. Prompt → named specialist seat (1 job),
Forge-only tools, hard gates, runnable scaffold, export zip. $0, stdlib only.
Real tool named in a prompt routes to our Forge copy; unknown tool → REA queue
(own copy via GitHub), never real-tool execution.

## Run
```bash
python3 app.py            # builder UI/API http://127.0.0.1:8786
python3 agentforge.py "video agent for FlowForge cinematic dialogue"
python3 -m unittest discover -s tests -v   # 7/7
```
API: `GET /api/health` · `GET /api/template/flowforge-video` · `POST /api/build {prompt}`

## FlowForge Video Agent (built-in exact template)
`video_agent.py` — seat Roger Deakins. Preflight first-generation-right
(refs sha-bound, identity/wardrobe lock, dialogue exact, no SFX between
words, continuity prev end-frame, excluded engines refused, x1) →
engine plan via own FlowForge switcher/motion → generate → technical probe →
exact 3840x2160 upscale before upload → ledger.jsonl every step.

### Better than Google Flow — honest scorecard
Better, proven: $0 / 0 credits, unlimited local, 10 isolated fleet instances,
identity-locked refs, continuity chaining, least-used rotation, judge>90
fail-closed (exactly 90 SEND_BACK), no-overwrite versioning, full ledger.
NOT better yet: raw generative acting/lip-sync. Local backend is keyframe-warp
morph (labelled, never counted cinematic-animated, unjudged = HOLD).
True-motion route = browser-seat engines (Vids Omni / YouTube Create Omni)
via dispatch plan, or a future own/open video model wired behind the same
agent interface — the agent, gates and ledger stay identical when it lands.

## PIPELINE-FIT
Use AgentForge when a pipeline needs a new named specialist agent/tool surface.
Record `agentforge: no-fit this run` otherwise; never fake utilization.

## Runner (GitHub Actions, CPU-only $0)
`runner.py` + vendored `brain/gemini_free.py` (from flowforge-free-runner/adapters)
+ `queue/tasks.json` + `state/state.json`. Queue->queued/running/done|hold,
Gemini free text brain OR explicit HOLD (never faked, no video generation,
no key/account rotation, secret value never printed). Result sha256-bound,
12/12 gate in `result.json`. Workflows: `.github/workflows/agentforge-runner.yml`
(workflow_dispatch nonce+prompt, artifact proof) + `agentforge-watchdog.yml`
(6h cron, tests+queue/state). Tests: `python3 -m unittest tests.test_runner -v` 6/6.
