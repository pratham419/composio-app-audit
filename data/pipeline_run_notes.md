# Pipeline run notes (honest, from the actual run)

This is what actually happened running the fan-out, not the idealized version.

## What happened
- Dispatched 10 parallel subagents (one per category, 10 apps each), each with
  real `WebSearch` + `WebFetch` tool access and the schema in `pipeline/schema.py`.
- 6 of 10 completed cleanly on the first pass: Support & Helpdesk, CRM & Sales,
  Data/SEO/Scraping, Developer/Infra, Marketing/Ads/Email/Social, AI/Research/Media.
- 4 of 10 (Ecommerce, Communications, Productivity, Finance) **failed mid-run**
  with `You've hit your org's monthly spend limit`, and separately this
  session's `WebSearch` budget was fully exhausted (200/200 calls) — some of
  the completed agents had themselves fanned out into extra child agents,
  which burned through the shared search budget faster than a flat 10-agent
  plan would have.
- **Fix applied**: re-ran the remaining 4 categories as WebFetch-only agents —
  given specific starting doc URLs up front (most of which were already in
  the assignment's own hints, e.g. `developer.intuit.com`, `docs.ramp.com`)
  and explicitly told not to call WebSearch (which would just fail) or spawn
  further sub-agents. This is a real, load-bearing constraint on the "agent
  doing the research" — not a hypothetical — and it changed how the last 4
  categories were run.

## Why this matters for the buildability audit itself
It's a small, honest parallel to the assignment's own subject matter: several
of the 100 apps (Google Ads developer tokens, Plaid production access, Meta
App Review) are gated the same way this pipeline just got gated — a resource
cap that's invisible until you hit it, then blocks everything until someone
with admin rights raises a limit. Worth keeping in the write-up as a concrete
example of what "the blocker" looks like in practice, from the inside.

## What this means for evidence quality
The WebFetch-only agents were pointed at specific, mostly-correct doc URLs
(seeded from the assignment's own app hints plus prior knowledge of common
doc-site URL patterns) rather than discovering them via search — so their
`evidence_urls` are still real, fetched pages, just not search-discovered.
Where a guessed URL 404'd, the agent said so rather than fabricating a page.
This is called out per-record in `confidence` and in the verification pass.
