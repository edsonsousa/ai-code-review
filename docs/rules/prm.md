# PRM — Prompt and context

Why each prompt and context rule matters, with a minimal example. Rule list and typical fixes: [checklist](../../references/checklist.md#prm--prompt-and-context-secondary). Examples are pseudocode.

[XML]: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/use-xml-tags
[RAG]: https://www.anthropic.com/news/contextual-retrieval
[TOOLS]: https://www.anthropic.com/engineering/writing-tools-for-agents

### PRM-01 Unstructured prompt, vague output contract

**Why:** When instructions, data and examples run together, the model guesses which is which. A vague output format gives a different shape each time.

**Noncompliant**
```
prompt = "summarize this and make it good " + doc + " like the example " + ex
```

**Compliant**
```
<instructions>Summarize in 3 bullets. If unsure, say "unclear".</instructions>
<example>...</example>
<document>{doc}</document>
```

**Refs:** [Anthropic: use XML tags][XML]

### PRM-02 Prompts scattered across the code

**Why:** Copies of the same prompt in different handlers drift apart. A fix lands in one place, and the bug stays in the others.

**Noncompliant**
```
handler_a: prompt = "You are a support bot. " + ...
handler_b: prompt = "You are a support agent. " + ...
```

**Compliant**
```
prompt = templates.render("support", user=u, question=q)   # one place
```

### PRM-03 Weak RAG

**Why:** Answers can only be as good as what retrieval finds. Bad chunking and no keyword search miss exact terms like error codes and IDs. Without citations, nobody can check the answer.

**Noncompliant**
```
chunks = split_every(doc, 500_chars)
docs = vector.search(query, k=3)
```

**Compliant**
```
chunks = split_by_headings(doc)
docs = rerank(query, vector.search(query, k=20) + keyword.search(query, k=20))[:5]
answer = call(question, docs, require="cite chunk ids")
```

**Refs:** [Anthropic: contextual retrieval][RAG]

### PRM-04 Unclear or overlapping tools

**Why:** The model picks tools from their names and descriptions alone. Vague or overlapping tools lead to wrong calls and wasted steps.

**Noncompliant**
```
tools = [get_data(q), fetch_info(q), search(q)]  # what is the difference?
```

**Compliant**
```
tools = [search_orders(customer_id, status) "Find a customer's orders by status.
         Returns id, date, total. Use for order questions only."]
```

**Refs:** [Anthropic: writing tools for agents][TOOLS]
