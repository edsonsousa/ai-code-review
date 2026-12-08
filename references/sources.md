# Sources

Base text: Chip Huyen, *AI Engineering: Building Applications with Foundation Models* (O'Reilly, 2024). Chapter map used in `checklist.md`:

| Ch. | Topic | Rules |
|---|---|---|
| 1 | Building AI applications, AI stack, use-case planning | ARC-03 |
| 2 | Foundation models, sampling, structured outputs | REL-03, REL-04, REL-08 |
| 3 | Evaluation methodology, model selection | COST-01, EVAL-02 |
| 4 | Evaluating AI systems, AI-as-a-judge | EVAL-01..03 |
| 5 | Prompt engineering, context, prompt attacks | SEC-01, SEC-02, PRM-01, PRM-02, OBS-03, EVAL-04 |
| 6 | RAG and agents, memory | SEC-06, SEC-09, REL-06, PRM-03, PRM-04, OBS-05 |
| 7 | Finetuning | ARC-03 |
| 8 | Dataset engineering | EVAL-02 (eval sets from feedback) |
| 9 | Inference optimization: TTFT, TPOT, caching, batching | COST-02..06, COST-08 |
| 10 | Architecture, guardrails, observability, user feedback | REL-01, REL-02, REL-05, OBS-01..04, ARC-01, ARC-02, ARC-04 |

Updates since the book (researched December 2026):

- **OWASP Top 10 for LLM Applications 2025** — LLM01 Prompt Injection, LLM02 Sensitive Information Disclosure, LLM03 Supply Chain, LLM04 Data and Model Poisoning, LLM05 Improper Output Handling, LLM06 Excessive Agency, LLM07 System Prompt Leakage, LLM08 Vector and Embedding Weaknesses, LLM09 Misinformation, LLM10 Unbounded Consumption. https://genai.owasp.org/llm-top-10/
- **OWASP Top 10 for Agentic Applications 2026** (Dec 2025) — ASI01 Agent Goal Hijack, ASI02 Tool Misuse and Exploitation, ASI03 Identity and Privilege Abuse, ASI04 Agentic Supply Chain Vulnerabilities, ASI05 Unexpected Code Execution, ASI06 Memory & Context Poisoning, ASI07 Insecure Inter-Agent Communication, ASI08 Cascading Failures, ASI09 Human-Agent Trust Exploitation, ASI10 Rogue Agents. https://genai.owasp.org/top-10-for-agentic-applications-2026/
- **MCP security**: tool poisoning (instructions hidden in tool descriptions/results), confused deputy and token passthrough, rug pulls (tool definitions changing after approval). OWASP MCP Security Cheat Sheet: https://cheatsheetseries.owasp.org/cheatsheets/MCP_Security_Cheat_Sheet.html · CSA, *MCP Security: Tool Poisoning and the Confused Deputy Problem* (May 2026): https://labs.cloudsecurityalliance.org/research-rb/csa-whitepaper-mcp-security-agentic-attack-surface-20260516/
- **OpenTelemetry GenAI semantic conventions**: `gen_ai.*` attributes for model spans, agent spans and MCP. Still "Development" status; moved to a separate repo in 2026, so pin the version you emit. https://github.com/open-telemetry/semantic-conventions-genai
- **Context engineering / context rot**: quality falls as context grows; keep the smallest high-signal context, compact long histories preserving objective and state, keep tool definitions stable for caching. Anthropic, *Effective context engineering for AI agents*; Chroma, *Context Rot*.
- **Agent Skills specification** (format of this repo): https://agentskills.io/specification

When a provider feature is named in a fix (structured outputs, prompt caching, batch API, compaction), check the provider's current docs: names and limits change often.
