"""
Shared schema/contract for the research pipeline.

Every app record — whether produced by research_agent.py (standalone,
API-driven run) or by a Claude Code subagent (the run used for this
submission, see README) — conforms to this shape. Keeping one contract
means the verification pass can diff two independently-produced records
field-by-field.
"""

APP_RECORD_SCHEMA = {
    "type": "object",
    "required": [
        "name", "category", "one_liner", "auth_methods", "self_serve",
        "self_serve_notes", "api_surface", "mcp_status",
        "buildability_verdict", "evidence_urls", "confidence",
    ],
    "properties": {
        "name": {"type": "string"},
        "category": {"type": "string"},
        "one_liner": {"type": "string"},
        "auth_methods": {"type": "array", "items": {"type": "string"}},
        "self_serve": {
            "type": "string",
            "enum": [
                "free_self_serve", "trial_self_serve", "paid_plan_required",
                "admin_approval_required", "partner_gated", "contact_sales",
                "unclear", "not_applicable",
            ],
        },
        "self_serve_notes": {"type": "string"},
        "api_surface": {"type": "string"},
        "mcp_status": {
            "type": "string",
            "enum": ["official_mcp", "community_mcp", "none_found"],
        },
        "buildability_verdict": {
            "type": "string",
            "enum": ["ready_today", "ready_with_workaround", "blocked"],
        },
        "blocker": {"type": ["string", "null"]},
        "evidence_urls": {"type": "array", "items": {"type": "string"}},
        "confidence": {"type": "string", "enum": ["high", "medium", "low"]},
    },
}

RESEARCH_PROMPT_TEMPLATE = """You are researching apps for an "agent toolkit buildability" audit
(Composio-style). For the app "{app_name}" ({hint}), use web search and fetch
REAL current developer documentation — do not answer from memory alone,
verify with an actually-fetched page and cite it.

Research and return a JSON object with these fields: name, category
("{category}"), one_liner, auth_methods (array), self_serve (enum — see
below), self_serve_notes, api_surface, mcp_status (enum), buildability_verdict
(enum), blocker (string or null), evidence_urls (array of REAL fetched URLs),
confidence ("high"|"medium"|"low").

self_serve enum: free_self_serve | trial_self_serve | paid_plan_required |
admin_approval_required | partner_gated | contact_sales | unclear |
not_applicable

mcp_status enum: official_mcp | community_mcp | none_found

buildability_verdict enum: ready_today | ready_with_workaround | blocked

If you cannot find public developer docs after a real search, say so
explicitly (self_serve: "unclear", buildability_verdict: "blocked",
blocker: "no public API docs found") instead of guessing.

Return ONLY the JSON object, no prose, no markdown fences.
"""
