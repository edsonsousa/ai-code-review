# ai-code-review

An [Agent Skill](https://agentskills.io) that reviews code calling LLMs and AI models, and lists problems with concrete fixes.

It covers security (prompt injection, excessive agency, unsafe output handling, secrets, MCP/tool supply chain), reliability (timeouts, retries, structured output, agent loop limits), cost and latency (model routing, `max_tokens`, prompt caching, batching, quotas), observability and evaluation. Rules are based on *AI Engineering* (Chip Huyen, 2024), updated with the OWASP Top 10 for LLM Applications 2025, the OWASP Top 10 for Agentic Applications 2026, MCP security guidance and the OpenTelemetry GenAI conventions. See [references/sources.md](references/sources.md).

Works with any stack: the scanner is regex-based Python (stdlib only) and recognizes SDKs (Anthropic, OpenAI, Google, Mistral, Cohere, Groq, Ollama, LiteLLM, LangChain, LlamaIndex, Vercel AI SDK, Spring AI, LangChain4j, Bedrock), raw HTTP endpoints and agent CLIs (`claude -p`, `codex exec`, `gemini -p`, `copilot`).

## Install

Claude Code (personal skill):

```bash
git clone https://github.com/<you>/ai-code-review ~/src/ai-code-review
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

The review never changes code. After reading the report, ask for the fixes you want.

### Scanner on its own

```bash
python3 scripts/scan.py path/to/repo            # markdown map
python3 scripts/scan.py path/to/repo --diff main # changed files only
python3 scripts/scan.py path/to/repo --json      # for CI or diffing two runs
```

The scanner lists model call sites and hints (possible injection points, unsafe sinks, missing timeouts/limits, repo-wide gaps such as no evals or no quotas). Hints are not findings: the agent confirms or dismisses each one by reading the code.

## How it works

1. `scripts/scan.py` builds the map of call sites and hints.
2. The agent reads project docs and the previous review.
3. It traces each flow end to end: entry → prompt build → call → output handling → side effects → tests/telemetry.
4. It applies [references/checklist.md](references/checklist.md) (rule IDs, severity criteria, typical fixes).
5. It writes the report from [assets/report-template.md](assets/report-template.md).
6. It runs the post-run checklist in [SKILL.md](SKILL.md) before answering.

Severity: **critical** (exploitable now), **high** (likely incident / one precondition), **medium** (degrades reliability, cost or quality), **low** (hygiene). User-facing or multi-tenant paths go up one level; prototypes and admin tools go down one.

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
