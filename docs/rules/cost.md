# COST — Cost and latency

Why each cost and latency rule matters, with a minimal example. Rule list and typical fixes: [checklist](../../references/checklist.md#cost--cost-and-latency-priority). Examples are pseudocode.

[LLM]: https://genai.owasp.org/llm-top-10/
[CACHE]: https://platform.claude.com/docs/en/build-with-claude/prompt-caching
[BATCH]: https://platform.claude.com/docs/en/build-with-claude/batch-processing
[STREAM]: https://platform.claude.com/docs/en/build-with-claude/streaming
[THINK]: https://platform.claude.com/docs/en/build-with-claude/extended-thinking
[CTX]: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
[ROT]: https://research.trychroma.com/context-rot
[MODELS]: https://platform.claude.com/docs/en/about-claude/models/choosing-a-model

### COST-01 Same large model for every task

**Why:** Small models handle classification, extraction and routing well at a fraction of the cost and latency. Paying for a large model on every step is waste.

**Noncompliant**
```
intent = call(LARGE_MODEL, "Classify: " + msg)
reply  = call(LARGE_MODEL, "Answer: " + msg)
```

**Compliant**
```
intent = call(SMALL_MODEL, "Classify: " + msg)    # confirmed with evals
reply  = call(LARGE_MODEL, "Answer: " + msg)
```

**Refs:** [Anthropic: choosing a model][MODELS]

### COST-02 No output token limit

**Why:** You pay per output token, and long outputs are also slow. Without a limit, a rambling or looping response costs as much as the provider allows.

**Noncompliant**
```
summary = client.create(model, prompt)
```

**Compliant**
```
summary = client.create(model, prompt, max_tokens=300)   # from observed sizes
```

**Refs:** [OWASP LLM10][LLM]

### COST-03 No prompt caching, or a prefix that breaks it

**Why:** A cached prefix is billed at a fraction of the price and processed faster. One timestamp at the top changes the prefix and every call misses the cache.

**Noncompliant**
```
system = "Now: " + now() + "\n" + LONG_INSTRUCTIONS + DOCS
```

**Compliant**
```
system = [LONG_INSTRUCTIONS + DOCS, cache=True]   # stable part first
user   = "Now: " + now() + "\n" + question        # volatile part last
```

**Refs:** [Anthropic: prompt caching][CACHE]

### COST-04 Context bloat

**Why:** Every token sent is paid for on every call, and answer quality drops as context grows ("context rot").

**Noncompliant**
```
prompt = "Answer using this table: " + db.dump("orders") + question
```

**Compliant**
```
rows = db.query("... WHERE customer = ? LIMIT 20", [id])
assert count_tokens(prompt) < BUDGET
history = compact(history) if too_long(history)
```

**Refs:** [Anthropic: effective context engineering][CTX] · [Chroma: context rot][ROT]

### COST-05 Bulk work through the synchronous API

**Why:** Batch APIs cost about half for work that can wait. Sending offline jobs one request at a time pays full price and is slower.

**Noncompliant**
```
for doc in all_documents: results.add(client.create(summarize(doc)))
```

**Compliant**
```
batch = client.batches.create([summarize(d) for d in all_documents])
```

**Refs:** [Anthropic: batch processing][BATCH]

### COST-06 Interactive feature not streaming

**Why:** Users judge speed by when the first words appear, not when the last do. A 15-second blank screen feels broken even if the answer is good.

**Noncompliant**
```
ui.show(client.create(model, prompt).text)
```

**Compliant**
```
for chunk in client.stream(model, prompt): ui.append(chunk)
```

**Refs:** [Anthropic: streaming][STREAM]

### COST-07 Unbounded consumption

**Why:** A public endpoint with no quota lets one user, bot or bug spend your monthly budget in an hour.

**Noncompliant**
```
POST /chat -> client.create(model, request.body)
```

**Compliant**
```
POST /chat:
    rate_limit(user, 20/min); quota(user.tenant, tokens_per_day)
    reject if len(request.body) > MAX_INPUT
```

**Refs:** [OWASP LLM10][LLM]

### COST-08 Identical calls not cached; independent calls in sequence

**Why:** Asking the same deterministic question twice pays twice. Running independent calls one after another adds their latencies together.

**Noncompliant**
```
a = call(p1); b = call(p2); c = call(p3)          # independent, sequential
```

**Compliant**
```
a, b, c = gather(cached(call, p1), cached(call, p2), cached(call, p3))
# cache key: prompt + model + params
```

### COST-09 Reasoning budget not matched to the task

**Why:** Thinking tokens are billed as output and add latency. Spending them on simple steps is waste; skipping them on hard reasoning hurts quality.

**Noncompliant**
```
call(model, "Is this spam?", thinking=HIGH)
```

**Compliant**
```
call(model, "Is this spam?", thinking=OFF)
call(model, "Plan the migration", thinking=ON, budget_tokens=8000)
```

**Refs:** [Anthropic: extended thinking][THINK]
