# ARC — Architecture

Why each architecture rule matters, with a minimal example. Rule list and typical fixes: [checklist](../../references/checklist.md#arc--architecture-secondary). Examples are pseudocode.

[ASI]: https://genai.owasp.org/top-10-for-agentic-applications-2026/
[AGENTS]: https://www.anthropic.com/engineering/building-effective-agents
[DEPRECATIONS]: https://platform.claude.com/docs/en/about-claude/model-deprecations

### ARC-01 No single gateway for model calls

**Why:** Timeouts, retries, logging, budgets and test fakes need one place to live. With calls scattered around, each one gets a different subset.

**Noncompliant**
```
handler_a: Client().create(...)
handler_b: requests.post(PROVIDER_URL, ...)
```

**Compliant**
```
llm = Gateway(timeout, retries, logging, budget)  # every call goes through it
handler_a: llm.call(...)
```

### ARC-02 Hardcoded model ids

**Why:** Providers retire models on a schedule. Ids hardcoded in many files turn a deprecation into a hunt across the codebase.

**Noncompliant**
```
client.create(model="model-2024-06-01", ...)      # in 12 files
```

**Compliant**
```
client.create(model=config.models.summarize, ...)
```

**Refs:** [Anthropic: model deprecations][DEPRECATIONS]

### ARC-03 Wrong technique for the problem

**Why:** Each step up (RAG, agent, fine-tuning) adds cost, latency and failure modes. Taking it without evidence adds complexity that buys nothing.

**Noncompliant**
```
agent with 15 tools to fill a fixed 3-step form
```

**Compliant**
```
step1 = call(extract); step2 = validate(step1); step3 = call(format, step2)
# move to an agent only when evals show the workflow falls short
```

**Refs:** [Anthropic: building effective agents][AGENTS]

### ARC-04 No human in the loop

**Why:** Users over-trust confident output. Uncertain or high-impact results applied as final, with no sources, edit or undo, turn model errors into user errors.

**Noncompliant**
```
crm.update(customer, model.call("Update fields from: " + email))
```

**Compliant**
```
proposal = model.call(...)
ui.review(proposal, sources=docs, actions=[approve, edit, reject])
crm.update(customer, approved_proposal, undo=True)
```

**Refs:** [ASI09][ASI]
