# Composio App Audit — 100 apps, agent-researched

Take-home for the AI Product Ops Intern role. Researches auth, self-serve
gating, API surface, and MCP/agent-toolkit buildability for 100 apps across
10 categories, using an agent pipeline (not by hand), then verifies the
agent's own output against real docs and reports accuracy honestly.

**Case study (start here):** https://claude.ai/code/artifact/c58b92c2-9a37-40c0-9f13-32e8380c7ce1
— one HTML page, ~2 min read. It has the findings table, the patterns, the
agent/pipeline explainer, and the verification results (pass-1 vs pass-2
accuracy) all in one place.

**Note on the case study link:** it's a private Claude Artifact under my
account — share it from the page's share menu (or ask me) if the reviewer
needs a link that works without my account being involved. The full page
source (with the same content) is also at `case_study/case_study.html` in
this repo if that's easier to open directly.

## What's in this repo

```
data/
  apps_master.json       the 100-app input list, as given in the assignment
  raw/                   pass-1 output per category (10 files, 10 apps each)
  verified.json           the merged, corrected dataset after the verification pass
  verification_log.json  every sampled app: pass-1 answer, what verification found, fix applied
pipeline/
  schema.py               the JSON schema every app record must match
  research_agent.py       standalone script: Claude API (web_search tool) + Composio API cross-check
  verify_agent.py          standalone script: independently re-derives an answer and diffs it against pass-1
case_study/
  case_study.html          the deliverable, source for the published artifact
analysis/
  patterns.py              computes the cluster/pattern stats from data/verified.json
```

## How this was actually run

The **agent doing the research is real** — it just ran two ways, on the same
prompt/schema contract (`pipeline/schema.py`):

1. **For this submission**: Claude Code, in one session, dispatched 10
   parallel subagents (one per category, 10 apps each). Each subagent used
   real `WebSearch` + `WebFetch` tool calls against live developer docs —
   not memory recall — and returned structured JSON matching the schema.
   That's the fan-out you can see in `data/raw/*.json`: every record carries
   `evidence_urls` that were actually fetched, not invented.
2. **Standalone / reproducible**: `pipeline/research_agent.py` runs the
   identical prompt through the Anthropic API directly, using Claude's
   native `web_search` server tool plus an optional Composio v3 API
   cross-check (`COMPOSIO_API_KEY`) to flag apps that already have a
   Composio toolkit. This is what you'd run to re-derive or extend the
   dataset outside Claude Code.

Why two paths instead of one script hitting a real Anthropic key end to
end: I didn't want to spend a separate paid API key doing something Claude
Code could already do natively in-session with the exact same tools
(search + fetch) and the exact same schema. The standalone script exists so
the pipeline is inspectable and rerunnable by someone who only has API
keys, not a Claude Code session — that was more useful than a script whose
one and only run happened where you can't see it.

**Where a human (me) was needed, honestly:**
- Writing/tuning the schema and the per-category prompts (what counts as
  "self-serve" vs "gated" needed judgment calls, spelled out in the prompts).
- Picking the verification sample and reading the flagged mismatches —
  the verifier can tell you two answers disagree, it can't always tell you
  which one is right without a human skimming the actual doc page.
- A handful of apps (see case study "Honest misses") that no agent pass —
  mine or the verifier's — could pin down cleanly: no public docs found,
  ambiguous product name, or docs that contradict themselves.

## Reproducing / extending

```bash
pip install anthropic requests
export ANTHROPIC_API_KEY=sk-ant-...
export COMPOSIO_API_KEY=...     # optional — enables the toolkit cross-check
python3 pipeline/research_agent.py --all --out-dir data/raw/
python3 pipeline/verify_agent.py --sample 20 --in data/raw/ --out data/verification_log.json
python3 analysis/patterns.py data/verified.json
```

## Verification approach (accuracy pass 1 → pass 2)

See the case study for the full breakdown. Short version: a sample of the
100 apps was independently re-checked by a second agent pass against the
actual docs pages (not against the first agent's answer), field by field.
Disagreements were resolved by a human (me) reading the source doc, then
folded back into `data/verified.json`. The case study reports both the
pass-1 agreement rate and the corrected pass-2 rate, and lists every miss.
