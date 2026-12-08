# ai-code-review

An [Agent Skill](https://agentskills.io) that reviews code calling LLMs and AI models and reports:

- **Problems** — something wrong now (risk, defect, waste), ranked by severity, each with a concrete fix.
- **Improvements** — the code works, but adopting a current best practice would pay off, ranked by impact and effort.

It covers security (prompt injection, excessive agency, unsafe output handling, secrets, MCP/tool supply chain), reliability (timeouts, retries, structured output, agent loop limits), cost and latency (model routing, `max_tokens`, prompt caching, batching, quotas), observability and evaluation. Rules are based on *AI Engineering* (Chip Huyen, 2024), updated with the OWASP Top 10 for LLM Applications 2025, the OWASP Top 10 for Agentic Applications 2026, MCP security guidance and the OpenTelemetry GenAI conventions. See [references/sources.md](references/sources.md).

Works with any stack: the scanner is regex-based Python (stdlib only) and recognizes SDKs (Anthropic, OpenAI, Google, Mistral, Cohere, Groq, Ollama, LiteLLM, LangChain, LlamaIndex, Vercel AI SDK, Spring AI, LangChain4j, Bedrock), raw HTTP endpoints and agent CLIs (`claude -p`, `codex exec`, `gemini -p`, `copilot`).

## Install

Claude Code (personal skill):

```bash
git clone https://github.com/edsonsousa/ai-code-review ~/src/ai-code-review
ln -s ~/src/ai-code-review ~/.claude/skills/ai-code-review
```

Per project: put the folder (or a symlink) at `.claude/skills/ai-code-review`. Other agents that support Agent Skills: copy the folder to their skills directory.

Requires Python 3.10+ and `git` (diff mode).

## Use

| Command | What it does |
|---|---|
| `/ai-code-review` | Full review of the repo. Writes `docs/ai-review-YYYY-MM-DD.md` and summarizes in chat. |
| `/ai-code-review diff [BASE]` | Reviews only files changed vs `BASE` (default `HEAD`) plus untracked files. Findings in chat. |
| "review the AI code", "audit the agent" | Same as full review. |

The agent also runs diff mode on its own after writing code that calls a model, if your agent picks the skill up from its description.

The review never changes code. After reading the report, ask for the fixes or improvements you want.

### Scanner on its own

```bash
python3 scripts/scan.py path/to/repo            # markdown map
python3 scripts/scan.py path/to/repo --diff main # changed files only
python3 scripts/scan.py path/to/repo --json      # for CI or diffing two runs
```

The scanner lists model call sites and hints (possible injection points, unsafe sinks, missing timeouts/limits, repo-wide gaps such as no evals or no quotas). Hints are not findings: the agent confirms or dismisses each one by reading the code.

## What it checks

47 rules in 7 areas. Each rule is a best practice: violating it in a harmful way is a problem; not using it where it would pay off is an improvement. Full details (typical fix, book chapter, OWASP refs) in [references/checklist.md](references/checklist.md).

<details>
<summary><b>SEC — Security</b> (11 rules)</summary>

- SEC-01 User input concatenated into prompts (direct prompt injection)
- SEC-02 Retrieved documents, web pages or tool results treated as instructions (indirect injection)
- SEC-03 Model output reaching HTML, SQL, shell, eval or file paths unsanitized
- SEC-04 Excessive agency: broad tools, no human approval, full-permission agent CLIs
- SEC-05 Hardcoded API keys, keys in the browser, secrets in prompts
- SEC-06 PII or other tenants' data sent to the model or logs; retrieval not filtered by tenant
- SEC-07 Security that depends on the system prompt staying secret
- SEC-08 Tool/MCP supply chain: unpinned servers, poisoned tool descriptions, token passthrough
- SEC-09 Memory or vector store written from untrusted content (memory poisoning)
- SEC-10 Model-generated code executed outside a sandbox
- SEC-11 Unauthenticated inter-agent messages; failures cascading between agents
</details>

<details>
<summary><b>REL — Reliability</b> (9 rules)</summary>

- REL-01 No timeout on model calls
- REL-02 Missing or wrong retries (no backoff/jitter, retrying 4xx, non-idempotent side effects)
- REL-03 JSON scraped from free text with no schema validation
- REL-04 `stop_reason` ignored: truncation and refusals treated as success
- REL-05 No fallback, or fallback that silently changes model or permissions
- REL-06 Agent loop with no step, budget or time limit
- REL-07 No concurrency control; stream errors and lost background jobs unhandled
- REL-08 Non-determinism where determinism is needed
- REL-09 Model output used as fact without grounding or checks (numbers, calculations, domain facts)
</details>

<details>
<summary><b>COST — Cost and latency</b> (9 rules)</summary>

- COST-01 Same large model for every task
- COST-02 No output token limit
- COST-03 No prompt caching on a large repeated prefix, or a prefix that breaks the cache
- COST-04 Context bloat: too much data sent, no token counting, no compaction
- COST-05 Bulk work not using the batch API
- COST-06 Interactive feature not streaming
- COST-07 No rate limit, quota or spend cap (unbounded consumption)
- COST-08 Identical calls not cached; independent calls run sequentially
- COST-09 Reasoning budget (thinking/effort) not matched to the task
</details>

<details>
<summary><b>OBS — Observability</b> (5 rules)</summary>

- OBS-01 Calls not logged with model, tokens, latency and cost, or logs full of PII
- OBS-02 No tracing across chains and agent runs (OpenTelemetry GenAI)
- OBS-03 Prompts not versioned
- OBS-04 No user feedback captured and linked to the call
- OBS-05 Agent actions and tool calls not audited
</details>

<details>
<summary><b>EVAL — Evaluation and tests</b> (5 rules)</summary>

- EVAL-01 Tests call the real model, or no tests around model calls
- EVAL-02 No eval set: prompt or model changes ship unmeasured
- EVAL-03 LLM-as-judge without a rubric, human calibration or bias control
- EVAL-04 No prompt-injection or out-of-scope tool cases in tests
- EVAL-05 Model or prompt switched with no side-by-side, shadow run or gradual rollout
</details>

<details>
<summary><b>PRM — Prompt and context</b> (4 rules)</summary>

- PRM-01 Instructions, data and examples mixed; vague output contract
- PRM-02 Prompts built by concatenation scattered across the code
- PRM-03 Weak RAG: naive chunking, no hybrid search or reranking, no citations
- PRM-04 Unclear or overlapping tool definitions
</details>

<details>
<summary><b>ARC — Architecture</b> (4 rules)</summary>

- ARC-01 No single gateway for model calls
- ARC-02 Hardcoded model ids; no deprecation plan
- ARC-03 Wrong technique (fine-tuning, RAG or agent where something simpler works)
- ARC-04 No human-in-the-loop: no sources, edit or undo for uncertain or high-impact output
</details>

## How it works

1. `scripts/scan.py` builds the map of call sites and hints.
2. The agent reads project docs and the previous review.
3. It traces each flow end to end: entry → prompt build → call → output handling → side effects → tests/telemetry.
4. It applies [references/checklist.md](references/checklist.md) (rule IDs, severity criteria, typical fixes).
5. It writes the report from [assets/report-template.md](assets/report-template.md).
6. It runs the post-run checklist in [SKILL.md](SKILL.md) before answering.

Severity: **critical** (exploitable now), **high** (likely incident / one precondition), **medium** (degrades reliability, cost or quality), **low** (hygiene). User-facing or multi-tenant paths go up one level; prototypes and admin tools go down one. Improvements: **impact** high/medium/low and **effort** S (< 1 day), M (days), L (a week+), at most 10 per review.

## Repository layout

```
SKILL.md                    instructions the agent follows (workflow + post-run checklist)
scripts/scan.py             stdlib scanner, read-only
scripts/test_scan.py        tests: python3 scripts/test_scan.py
references/checklist.md     rules by area (SEC, REL, COST, OBS, EVAL, PRM, ARC)
references/sources.md       book chapter map and current sources
assets/report-template.md   report format
```

## Extending

- **New rule**: add a row to `references/checklist.md` (ID, check, fix, refs).
- **New scanner signal**: add a tuple to `LINE_SIGNALS`, `FILE_CHECKS` or `REPO_CHECKS` in `scripts/scan.py`, with a case in `scripts/test_scan.py`. The tests fail if the scanner emits a rule ID that is not in the checklist.
- **New SDK or CLI**: add a pattern to `CALL_SITES`.
- **False positive**: tighten the regex and add the false-positive line to the tests as a negative case.

Run `python3 scripts/test_scan.py` before opening a PR.

## License

MIT
