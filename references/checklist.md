# AI code review checklist

One rule per line item. Every finding in a report cites one of these IDs.
`Ch.N` = chapter of *AI Engineering* (Chip Huyen, 2024). `LLMxx` = OWASP Top 10 for LLM Applications 2025.
`ASIxx` = OWASP Top 10 for Agentic Applications 2026. Areas marked **priority** must always appear in the report.

## Problems and improvements

Each rule is a best practice. When the code violates it in a way that causes risk or harm now, report a **problem** (with severity). When the code works but adopting the practice would pay off, report an **improvement** (with impact and effort). Never both for the same issue.

| Improvement impact | Meaning |
|---|---|
| high | Clear gain on a main path: large cost/latency cut, quality jump, or removes a whole class of future problems. |
| medium | Noticeable gain on some paths, or makes the next changes much safer. |
| low | Nice to have. |

Effort: **S** under a day, **M** a few days, **L** a week or more / needs design.

## Severity (problems)

| Level | Use when |
|---|---|
| critical | Exploitable now, or will cause harm with no extra precondition: live secret in code, model output reaching shell/SQL/eval, cross-tenant data in prompt or retrieval, agent with destructive tools and no approval on untrusted input. |
| high | Likely incident in production, or security weakness with one precondition: prompt injection into a model that has tools or writes data, no timeout on a request path, unbounded agent loop, public endpoint with no quota. |
| medium | Degrades reliability, cost or quality, or a missing safety net: JSON scraped with regex and not validated, no prompt caching on a large repeated prefix, no evals, no retry on 429/5xx. |
| low | Hygiene: hardcoded model id, verbose logs, prompt scattered across files. |

Raise one level when the path is user-facing or multi-tenant; lower one level for prototypes, scripts and admin-only tools. Say which adjustment you applied.

---

## SEC — Security (priority)

| ID | Check | Typical fix | Refs |
|---|---|---|---|
| SEC-01 | User input concatenated into prompt text with no separation from instructions. | Put instructions in the system prompt; wrap user input in delimiters (`<user_input>…</user_input>`); tell the model the content is data; never let input change role/format; limit input length. Injection cannot be fully prevented, so also limit what the model can do (SEC-04). | LLM01, Ch.5 |
| SEC-02 | Indirect injection: retrieved documents, web pages, emails, tool results or file contents enter the prompt as if trusted. | Mark external content as untrusted data; strip/neutralize instructions where possible; never give the same call both untrusted content and high-privilege tools without approval; "spotlighting" (tagging/encoding source). | LLM01, ASI01, Ch.5–6 |
| SEC-03 | Model output used unsafely: HTML rendering, SQL, shell, `eval`, file paths, URLs, redirects, deserialization. | Treat output as untrusted user input: escape/sanitize HTML (DOMPurify / allowlist), parameterized queries, no shell; validate against a schema and allowlists before acting. | LLM05, ASI05 |
| SEC-04 | Excessive agency: tools broader than the task (generic shell, write-all DB, full-permission agent CLIs like `--yolo`), destructive actions with no human approval, agent runs with the server's identity instead of the user's. | Least privilege per tool; read-only by default; human approval for irreversible/external actions; scoped short-lived credentials; dry-run mode. | LLM06, ASI02, ASI03 |
| SEC-05 | Secrets: API keys in code/config committed, keys sent to the browser, secrets placed in prompts or system prompts. | Load from env/secret manager; server-side calls only; redact before prompts and logs; rotate any leaked key. | LLM02, LLM07 |
| SEC-06 | Sensitive data: PII or other tenants' data sent to the model or written to logs/traces without need; retrieval/memory not filtered by tenant/user permissions. | Minimize fields sent; filter retrieval by `tenant_id`/ACL *in the query*, not after; redact logs; data retention settings with the provider. | LLM02, LLM08, Ch.6 |
| SEC-07 | Security relies on the system prompt staying secret (rules, keys, internal URLs in the prompt). | Assume the system prompt leaks; enforce authorization in code, not in instructions. | LLM07 |
| SEC-08 | Tool / MCP / plugin supply chain: unpinned MCP servers or tool packages, tool descriptions from third parties loaded unreviewed, user tokens passed through to downstream servers, tool definitions that can change after approval ("rug pull"). | Pin versions; review and diff tool descriptions; per-server audience-bound tokens (no passthrough); treat each server as untrusted; sandbox local servers. | LLM03, ASI04, OWASP MCP cheat sheet |
| SEC-09 | Memory / context poisoning: long-term memory, summaries or vector store written from untrusted content without provenance; one user's content can influence others. | Store provenance; scope memory per user/tenant; validate before persisting; allow review/expiry. | LLM04, ASI06 |
| SEC-10 | Model-generated code or commands executed outside a sandbox. | Sandboxed runtime (container, no network, CPU/time limits); allowlisted commands. | ASI05 |
| SEC-11 | Multi-agent: messages between agents trusted without authentication; one agent's failure or injection cascades to others. | Authenticate/validate inter-agent messages; isolate contexts; circuit breakers between agents. | ASI07, ASI08, ASI10 |

## REL — Reliability (priority)

| ID | Check | Typical fix | Refs |
|---|---|---|---|
| REL-01 | No timeout on model calls (or the default is minutes long on a user request path). | Explicit timeout per call type; overall deadline for chains; cancel on client disconnect. | Ch.10 |
| REL-02 | No retry, or retry on everything: 400s retried, no backoff, no jitter, `retry-after` ignored, non-idempotent side effects repeated. | Retry only 408/429/5xx/overloaded with exponential backoff + jitter, honor `retry-after`, cap attempts; make tool side effects idempotent (idempotency keys). Note: official SDKs retry by default; confirm settings instead of adding a second layer. | Ch.10 |
| REL-03 | Output parsed by regex/`JSON.parse` on free text with no schema validation. | Use native structured outputs (JSON schema / tool use / `response_format`); still validate (zod, pydantic, Jackson + bean validation) and handle failures with one repair retry or a clear error. | Ch.2, Ch.5 |
| REL-04 | `stop_reason`/`finish_reason` ignored: truncated output (`max_tokens`), refusals, content filters or tool-use stops treated as success. | Check stop reason; on truncation retry with more tokens or continue; surface refusals distinctly. | Ch.2 |
| REL-05 | No fallback when the provider/model is down, or fallback silently changes behavior (different model, different permissions). | Fallback model/provider with the same contract and permissions; degrade gracefully (cached answer, manual path); log when fallback is used. | Ch.10 |
| REL-06 | Agent loop without bounds: no max steps, no token/cost budget, no wall-clock limit, no detection of repeated tool calls. | Max iterations, budget per run, timeout, loop detection, clean stop with partial result. | LLM10, ASI08, Ch.6 |
| REL-07 | No client-side concurrency control: bursts hit provider rate limits; streaming errors mid-response not handled; background jobs lost on restart. | Concurrency limiter/queue; handle stream errors and partial output; persist job state. | Ch.9–10 |
| REL-08 | Non-determinism where determinism is needed (classification, extraction, grading) and no tolerance for variance. | Low temperature for deterministic tasks; validate; run evals to measure variance; don't assume identical outputs. | Ch.2 |
| REL-09 | Model output used as fact without grounding or checks: numbers, calculations, prices, dates, citations, domain facts (health, legal, finance) shown or stored as true. | Compute deterministic values in code (math, totals, unit conversions); ground answers in provided data and require sources; validate ranges and cross-check against reference data; let the model say "I don't know"; label generated content. | LLM09, Ch.2, Ch.4 |

## COST — Cost and latency (priority)

| ID | Check | Typical fix | Refs |
|---|---|---|---|
| COST-01 | Same large model for every task, including simple classification/extraction/routing. | Route by task: small/fast model for simple steps, large for reasoning; measure quality per model with evals before switching. | Ch.3, Ch.10 |
| COST-02 | No output token limit, or limit far above the expected size. | Set `max_tokens` per call type from observed output sizes. | LLM10, Ch.9 |
| COST-03 | No prompt caching on a large, repeated prefix (system prompt, tool definitions, documents), or the prefix changes every call (timestamps, ids at the top, tool order changing). | Stable content first, volatile last; enable provider caching (`cache_control`, automatic prefix caching); keep tool definitions stable; measure cache hit rate. | Ch.9 |
| COST-04 | Context bloat: whole tables/files/histories sent when a subset would do; no token counting; long conversations never compacted. | Retrieve only what's needed; count tokens before sending; summarize/compact long histories keeping objective and current state; clear old tool results. ("Context rot": quality drops as input grows.) | Ch.5–6, Ch.9 |
| COST-05 | Bulk/offline work sent through the synchronous API one request at a time. | Batch API (≈50% cheaper) for non-interactive jobs; parallelize independent calls with a concurrency cap. | Ch.9 |
| COST-06 | Interactive feature waits for the full response before showing anything. | Stream tokens to the UI (TTFT matters more than total time for chat); show progress for long jobs. | Ch.9 |
| COST-07 | Unbounded consumption: public or per-user endpoints with no rate limit, quota or spend cap; no alert on spend. | Per-user/tenant rate limits and token budgets; max input size; spend alerts and hard caps. | LLM10 |
| COST-08 | Repeated identical calls not cached; sequential calls that could run in parallel. | Exact-match cache for deterministic requests (keyed by prompt+model+params); parallelize independent steps. | Ch.9 |
| COST-09 | Reasoning budget not matched to the task: extended thinking / high effort on simple steps, or none on hard multi-step reasoning. | Set thinking/effort per call type; measure quality vs cost with evals; cap thinking tokens. | Ch.2, Ch.9 |

## OBS — Observability (priority)

| ID | Check | Typical fix | Refs |
|---|---|---|---|
| OBS-01 | Calls not logged with model, tokens in/out (incl. cache), latency, stop reason, cost, request id — or logs dump full prompts/responses with PII. | Structured log per call with metadata; raw content only behind a flag, redacted, with retention limits. | Ch.10 |
| OBS-02 | No tracing across a chain/agent run (which step, which tool, how long, how much). | OpenTelemetry with GenAI semantic conventions (`gen_ai.*` attributes, still "Development" status — pin the version) or an LLM observability tool; one trace per user request/run. | Ch.10 |
| OBS-03 | Prompts not versioned: can't tell which prompt produced a given output. | Prompts in files/data with a version or hash; log it on each call. | Ch.5 |
| OBS-04 | No way to capture user feedback (thumbs, edits, regenerations, abandonment) linked to the call that produced the output. | Record explicit and implicit feedback with the trace id; feed it into eval sets. | Ch.10 |
| OBS-05 | Agent actions and tool calls not audited (who/what/when/with which input). | Append-only audit log of tool calls and human approvals. | ASI09, Ch.6 |

## EVAL — Evaluation and tests (priority)

| ID | Check | Typical fix | Refs |
|---|---|---|---|
| EVAL-01 | Unit/integration tests call the real model, or there are no tests around model calls. | Fake the model at the gateway boundary (scripted responses, including malformed JSON, refusals, timeouts, tool calls) so tests are deterministic and free. | Ch.4 |
| EVAL-02 | No eval set for AI features: prompt or model changes ship without measuring quality. | Small golden set per feature (start with 20–50 real cases incl. edge cases), automated scoring, run on every prompt/model change; track results over time. | Ch.3–4 |
| EVAL-03 | LLM-as-judge used without a rubric, without checking agreement with humans, or with the same model judging itself; position bias in pairwise comparisons. | Explicit rubric/scale; calibrate on human-labeled samples; different/stronger judge; swap order in pairwise; log judge prompt version. | Ch.4 |
| EVAL-04 | Security behavior never tested: no prompt-injection or jailbreak cases, no tests that tools refuse out-of-scope actions. | Add adversarial cases to the eval set and tests (direct + indirect injection, data exfiltration attempts). | LLM01, Ch.5 |
| EVAL-05 | Model or prompt switched in production with no comparison: no side-by-side, shadow run or gradual rollout. | Run the eval set on old vs new; shadow traffic or A/B with a feature flag; keep a quick rollback. | Ch.3–4, Ch.10 |

## PRM — Prompt and context (secondary)

| ID | Check | Typical fix | Refs |
|---|---|---|---|
| PRM-01 | Prompt mixes instructions, data and examples with no structure; output contract vague. | Clear sections (XML tags), explicit output format, a few representative examples, say what to do when unsure. | Ch.5 |
| PRM-02 | Prompts built by string concatenation spread across handlers; duplicated variants drift. | One template per task in one place; shared pieces composed explicitly. | Ch.5 |
| PRM-03 | RAG quality: naive chunking, no hybrid/keyword search for exact terms, no reranking, no citations, stale index, no measurement of retrieval quality. | Chunk by structure; hybrid search + rerank; return sources; reindex on change; measure recall/precision on an eval set. | Ch.6 |
| PRM-04 | Tool definitions unclear (vague names/descriptions, overlapping tools, huge schemas) so the model picks wrong tools. | Few, well-named tools with precise descriptions and examples; return concise, model-readable results and actionable errors. | Ch.6 |

## ARC — Architecture (secondary)

| ID | Check | Typical fix | Refs |
|---|---|---|---|
| ARC-01 | Model calls scattered across the code with no single gateway, so timeouts, retries, logging, budgets and fakes can't be applied in one place. | One gateway/client wrapper used by every call. | Ch.10 |
| ARC-02 | Model ids hardcoded in many places; no plan for model deprecation. | Model ids in config/data; one place to change; track provider deprecation dates. | Ch.10 |
| ARC-03 | Wrong technique for the problem: fine-tuning where prompting/RAG would do, RAG where data fits in context, agent where a fixed workflow would do. | Start with prompting → RAG → workflow → agent → fine-tuning, moving on only with eval evidence. | Ch.1, Ch.7 |
| ARC-04 | No human-in-the-loop design: uncertain or high-impact outputs shown/applied as final; users can't see sources, edit or undo. | Show confidence/sources; let users edit/approve; undo for agent actions. | Ch.10, ASI09 |
