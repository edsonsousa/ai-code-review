# AI code review — {project} — {YYYY-MM-DD}

- **Mode:** full | diff ({base}..working tree)
- **Scope:** {files/dirs reviewed}
- **Model call sites:** {N} ({kinds: SDK / HTTP / CLI / gateway})
- **Previous review:** {path or "none"} — {resolved N, still open N, new N}
- **Severity adjustments:** {e.g. "prototype under docs/: lowered one level"}

## Summary

| critical | high | medium | low |
|---|---|---|---|
| {n} | {n} | {n} | {n} |

Improvements: {n} ({n} high impact).

{2–4 sentences: the most important risks, the first thing to fix, and the improvement with the best payoff.}

## Problems

Something wrong now. Sorted by severity, then area. One row per problem; the same problem in several places is one row listing all locations.

| # | Sev | Rule | Location | Problem | Suggested fix |
|---|---|---|---|---|---|
| 1 | critical | SEC-03 | `src/x.js:42` | {what is wrong and the concrete impact} | {specific change, ideally naming the API/option} |

### Details

Only for critical/high problems that need more than one row: the failure scenario (input → wrong outcome) and a short code sketch of the fix.

#### 1. {title}
{scenario}

```{lang}
{fix sketch}
```

## Improvements

Nothing broken, but adopting the practice pays off. Sorted by impact, then lowest effort. At most 10.

| # | Impact | Effort | Rule | Where | Improvement | Expected benefit |
|---|---|---|---|---|---|---|
| 1 | high | S | COST-03 | `src/gateway.ts` | {practice to adopt and how} | {concrete gain: e.g. ~50% input cost on repeated system prompt} |

## Coverage

Each priority area must be listed, with "none" when clean.

| Area | Problems | Improvements |
|---|---|---|
| SEC Security | {n / none} | {n / none} |
| REL Reliability | … | … |
| COST Cost & latency | … | … |
| OBS Observability | … | … |
| EVAL Evaluation & tests | … | … |
| PRM / ARC (secondary) | … | … |

## Scanner hints dismissed

{rule `file:line` — why it is not a problem (e.g. innerHTML only receives escaped data). Keeps the next review from re-checking.}

## What is done well

{Short list. Helps keep good patterns when the code changes.}
