# OBS — Observability

Why each observability rule matters, with a minimal example. Rule list and typical fixes: [checklist](../../references/checklist.md#obs--observability-priority). Examples are pseudocode.

[ASI]: https://genai.owasp.org/top-10-for-agentic-applications-2026/
[OTEL]: https://github.com/open-telemetry/semantic-conventions-genai

### OBS-01 Calls not logged, or logs full of PII

**Why:** Without model, tokens, latency and cost per call, you can't explain a bill or a slowdown. Logging full prompts copies user data into a system with weaker controls.

**Noncompliant**
```
log.info("prompt=" + prompt + " answer=" + answer)
```

**Compliant**
```
log.info(model=m, input_tokens=u.input, output_tokens=u.output,
         cache_read=u.cache_read, latency_ms=t, stop_reason=r, request_id=id)
```

**Refs:** [OpenTelemetry GenAI conventions][OTEL]

### OBS-02 No tracing across chains and agent runs

**Why:** An agent run is many calls and tool steps. Without one trace per run, you can't tell which step was slow, failed or cost the most.

**Noncompliant**
```
plan = call(...); result = tool(...); answer = call(...)   # unrelated logs
```

**Compliant**
```
with span("agent.run"):
    with span("gen_ai.chat", model=m): plan = call(...)
    with span("tool.search"): result = tool(...)
```

**Refs:** [OpenTelemetry GenAI conventions][OTEL]

### OBS-03 Prompts not versioned

**Why:** When output quality changes, you need to know which prompt produced it. Without a version, you can't compare or roll back.

**Noncompliant**
```
prompt = f"You are a helpful assistant... {data}"   # edited in place
```

**Compliant**
```
tpl = prompts.load("summarize", version="v7")
log.info(prompt_version=tpl.version)
```

### OBS-04 No user feedback captured

**Why:** User thumbs, edits and regenerations are the cheapest quality signal you have. Not linked to the call, they can't tell you what went wrong.

**Noncompliant**
```
POST /feedback {thumbs: "down"}                   # no link to the call
```

**Compliant**
```
POST /feedback {trace_id, thumbs: "down", edited_text}
eval_set.add_if_down(trace_id)
```

### OBS-05 Agent actions not audited

**Why:** When an agent deletes or sends something, you need to show who asked, what ran, with which input and who approved it.

**Noncompliant**
```
tool.delete_file(path)
```

**Compliant**
```
audit.append(user, tool="delete_file", args={path}, approved_by=reviewer, at=now())
tool.delete_file(path)
```

**Refs:** [ASI09][ASI]
