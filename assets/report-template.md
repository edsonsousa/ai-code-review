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

{2–4 sentences: the most important risks and the first thing to fix.}

## Findings

Sorted by severity, then area. One row per problem; the same problem in several places is one finding listing all locations.

| # | Sev | Rule | Location | Problem | Suggested fix |
|---|---|---|---|---|---|
| 1 | critical | SEC-03 | `src/x.js:42` | {what is wrong and the concrete impact} | {specific change, ideally naming the API/option} |

### Details

Only for critical/high findings that need more than one row: the failure scenario (input → wrong outcome) and a short code sketch of the fix.

#### 1. {title}
{scenario}

```{lang}
{fix sketch}
```

## Coverage

Each priority area must be listed, with "no findings" when clean.

| Area | Result |
|---|---|
| SEC Security | {n findings / no findings} |
| REL Reliability | … |
| COST Cost & latency | … |
| OBS Observability | … |
| EVAL Evaluation & tests | … |
| PRM / ARC (secondary) | … |

## Scanner hints dismissed

{rule `file:line` — why it is not a problem (e.g. innerHTML only receives escaped data). Keeps the next review from re-checking.}

## What is done well

{Short list. Helps keep good patterns when the code changes.}
