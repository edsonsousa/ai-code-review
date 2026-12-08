---
name: ai-code-review
description: Reviews code that calls LLMs or AI models (Anthropic, OpenAI, Gemini, local models, agent CLIs, LangChain, Spring AI, MCP, RAG, agents) and lists problems with concrete fixes across security (prompt injection, excessive agency, output handling, secrets), reliability (timeouts, retries, structured output, agent loop limits), cost and latency (model choice, max_tokens, prompt caching, batching, quotas), observability and evaluation. Use when the user types /ai-code-review, asks to review or audit AI/LLM/agent code, or right after writing or changing code that calls a model (diff mode).
license: MIT
metadata:
  version: "0.1.0"
---

# AI code review

Review code that calls models and report problems with suggested fixes. **Review only**: do not change code unless the user asks after reading the report.

Files (`SKILL_DIR` = directory of this file; resolve symlinks):
- `scripts/scan.py` — stdlib scanner: model call sites and risk hints. Read-only.
- `references/checklist.md` — the rules (IDs, severity criteria, typical fixes). Read it before reviewing.
- `assets/report-template.md` — report format.

## Modes

| Invocation | Scope | Output |
|---|---|---|
| `/ai-code-review` | Whole repo | `docs/ai-review-YYYY-MM-DD.md` + short chat summary |
| `/ai-code-review diff [BASE]` | Files changed vs `BASE` (default `HEAD`) plus untracked | Findings in chat only |
| Proactive, after you wrote/changed model-calling code | Same as diff | Findings in chat only |

Write the report in the language the user is using. Keep rule IDs, code and identifiers as they are.

## Workflow

### 1. Scan

```bash
python3 "$SKILL_DIR/scripts/scan.py" <repo>            # full
python3 "$SKILL_DIR/scripts/scan.py" <repo> --diff BASE # diff
```

The output is a map, not findings: call sites, line signals, checks for things missing in files that call models, and repo-wide gaps. If it finds no call sites, search for wrappers by hand (`grep -ri "llm\|model\|completion\|prompt"`) before concluding the project has none.

### 2. Read context

- `CLAUDE.md`, `README`, architecture/ADR docs: intended design, tenant model, what is prototype vs production.
- The latest `docs/ai-review-*.md`, if any: compare at the end (resolved / still open / new).

### 3. Trace every flow

For each call site, follow the whole path. Do not review lines in isolation.

1. **Entry**: who triggers it (public endpoint, logged-in user, job, another agent)? Is the caller authenticated and rate limited?
2. **Prompt build**: where does each piece come from (constant, user, DB, retrieval, tool result, other tenant)? Is untrusted content separated from instructions?
3. **Call**: model, timeout, retries, max tokens, caching, streaming, fallback. If there is a shared gateway/wrapper, review it once and then check whether every call goes through it.
4. **Output handling**: parsing and validation, `stop_reason`, where the output goes (HTML, DB, shell, tools, another model, the user).
5. **Side effects**: tools and their permissions, approvals, idempotency, audit.
6. **Tests and telemetry**: is this flow covered by a fake-model test, an eval case, logs with tokens/latency?

### 4. Apply the checklist

Go through every area in `references/checklist.md`. Priority areas (SEC, REL, COST, OBS, EVAL) must each end with findings or an explicit "no findings". Then PRM and ARC.

For each scanner hint: confirm it by reading the code, or dismiss it with a one-line reason (goes to "Scanner hints dismissed"). Never copy a hint into findings unconfirmed.

Look beyond the scanner. It cannot see:
- indirect injection through retrieved documents, emails, web pages or tool results (SEC-02);
- missing tenant/permission filters on retrieval or memory (SEC-06, SEC-09);
- destructive tools without approval (SEC-04), confused deputy / token passthrough in MCP (SEC-08);
- ignored `stop_reason` / truncation (REL-04), fallback that changes permissions (REL-05);
- cache-breaking prompt order (COST-03), context bloat (COST-04), wrong model for the task (COST-01);
- missing feedback capture (OBS-04), judge without calibration (EVAL-03).

### 5. Classify and write

- Severity per the table in the checklist, with the stated adjustments (user-facing/multi-tenant up, prototype/admin down). Say which adjustment you used.
- One finding per problem; list all locations. Each finding: severity, rule ID, `file:line`, the problem with its concrete impact, and a specific fix (name the API option, library or pattern).
- Critical/high findings get a failure scenario (input → wrong outcome) and a short fix sketch.
- Redact secrets: never reproduce a key, token or personal data in the report.
- Full mode: fill `assets/report-template.md`, save to `docs/ai-review-YYYY-MM-DD.md` (create `docs/` if missing; add `-2` if the file exists). Diff mode: same findings table in chat.

### 6. Verify (required)

Run the checklist below before answering. Fix the report until every item holds; if one cannot hold, say which and why in the chat summary.

## Post-run checklist

- [ ] Scanner ran (or the reason it could not is stated).
- [ ] Every call site in the scanner inventory, plus wrappers found by hand, was traced end to end.
- [ ] Every scanner hint is either a confirmed finding or listed under "Scanner hints dismissed" (full mode).
- [ ] Every finding has severity, a rule ID that exists in `references/checklist.md`, `file:line`, impact and a concrete fix.
- [ ] Findings are sorted by severity; duplicates merged.
- [ ] SEC, REL, COST, OBS and EVAL each appear in Coverage with findings or "no findings".
- [ ] Critical/high findings have a failure scenario.
- [ ] No secret, token or personal data appears in the report.
- [ ] Full mode: report saved at `docs/ai-review-YYYY-MM-DD.md`; compared with the previous report if one exists.
- [ ] No code was changed.
- [ ] Chat summary: counts per severity, the top 3 findings, the report path, and an offer to apply fixes.
