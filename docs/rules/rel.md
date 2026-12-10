# REL — Reliability

Why each reliability rule matters, with a minimal example. Rule list and typical fixes: [checklist](../../references/checklist.md#rel--reliability-priority). Examples are pseudocode.

[LLM]: https://genai.owasp.org/llm-top-10/
[ASI]: https://genai.owasp.org/top-10-for-agentic-applications-2026/
[JITTER]: https://aws.amazon.com/blogs/architecture/exponential-backoff-and-jitter/
[IDEM]: https://docs.stripe.com/api/idempotent_requests
[SRE-OVERLOAD]: https://sre.google/sre-book/handling-overload/
[SRE-CASCADE]: https://sre.google/sre-book/addressing-cascading-failures/
[SO-OPENAI]: https://platform.openai.com/docs/guides/structured-outputs
[STOP]: https://platform.claude.com/docs/en/build-with-claude/handling-stop-reasons
[AGENTS]: https://www.anthropic.com/engineering/building-effective-agents

### REL-01 No timeout on model calls

**Why:** Model calls can hang for minutes. Without a timeout, slow requests pile up, hold threads and connections, and the whole service stalls.

**Noncompliant**
```
answer = client.create(model, messages)          # SDK default: up to 10 min
```

**Compliant**
```
answer = client.create(model, messages, timeout=30s)
```

**Refs:** [Google SRE: cascading failures][SRE-CASCADE]

### REL-02 Missing or wrong retries

**Why:** 429 and 5xx errors are routine with model APIs. Retrying without backoff makes overload worse; retrying a 400 never works; retrying a side effect repeats it.

**Noncompliant**
```
for i in 1..5:
    try: return call()
    except AnyError: continue                     # instant, retries 400s too
```

**Compliant**
```
retry(call, on=[408, 429, 5xx], backoff=exponential+jitter,
      honor="retry-after", max_attempts=4)
tool.refund(order, idempotency_key=run_id)
```

**Refs:** [AWS: backoff and jitter][JITTER] · [Stripe: idempotent requests][IDEM]

### REL-03 JSON scraped from free text

**Why:** Free text drifts: extra prose, missing fields, wrong types. A regex parse breaks at runtime, often far from the call.

**Noncompliant**
```
data = json.parse(regex.find("{.*}", answer))
```

**Compliant**
```
answer = client.create(..., response_schema=Invoice)
invoice = Invoice.validate(answer)                # fail clearly or retry once
```

**Refs:** [OpenAI: structured outputs][SO-OPENAI]

### REL-04 Stop reason ignored

**Why:** A response cut by `max_tokens`, a refusal or a content filter still looks like success. You store half a JSON or show a refusal as an answer.

**Noncompliant**
```
return response.text
```

**Compliant**
```
if response.stop_reason == "max_tokens": retry_with_more_tokens()
if response.stop_reason == "refusal": return Refused()
return response.text
```

**Refs:** [Anthropic: handling stop reasons][STOP]

### REL-05 No fallback, or a fallback that changes behavior

**Why:** Providers go down. With no fallback, your feature goes down with them. A silent fallback to a different model or permissions changes results without anyone noticing.

**Noncompliant**
```
try: return primary.call(req)
except: return other_model.call(req, tools=ALL_TOOLS)   # silent, broader tools
```

**Compliant**
```
try: return primary.call(req)
except Unavailable:
    log.warn("fallback used")
    return backup.call(req, tools=req.tools)      # same contract
```

**Refs:** [Google SRE: cascading failures][SRE-CASCADE]

### REL-06 Unbounded agent loop

**Why:** An agent that repeats a failing tool call has no reason to stop. It burns tokens and money until something external kills it.

**Noncompliant**
```
while not done:
    done = agent.step()
```

**Compliant**
```
for step in 1..20:
    if spent > budget or elapsed > 5min or repeats(last_calls): break
    if agent.step(): break
return partial_result()
```

**Refs:** [OWASP LLM10][LLM], [ASI08][ASI] · [Anthropic: building effective agents][AGENTS]

### REL-07 No concurrency control, unhandled streams, lost jobs

**Why:** Bursts of parallel calls hit rate limits all at once. Streams can fail mid-response. Jobs held only in memory vanish on restart.

**Noncompliant**
```
parallel_map(call, ten_thousand_items)
```

**Compliant**
```
limiter = Semaphore(8)
parallel_map(lambda x: with limiter: call(x), items)
queue.persist(job)                                # survives restarts
```

**Refs:** [Google SRE: handling overload][SRE-OVERLOAD]

### REL-08 Non-determinism where determinism is needed

**Why:** The same input can give different labels on different runs. Classification, extraction or grading that flips between runs is a bug users will see.

**Noncompliant**
```
label = client.create(model, prompt, temperature=1.0)
```

**Compliant**
```
label = client.create(model, prompt, temperature=0, schema=Label)
# measure variance on the eval set; don't assume identical outputs
```

### REL-09 Model output used as fact

**Why:** Models produce fluent, confident wrong numbers, dates and citations. Stored or shown as true, they become your error.

**Noncompliant**
```
total = model.call("Sum these line items: " + items)
invoice.total = total
```

**Compliant**
```
invoice.total = sum(i.price * i.qty for i in items)   # compute in code
answer = model.call(question, context=docs, require="cite sources")
```

**Refs:** [OWASP LLM09][LLM]
