#!/usr/bin/env python3
"""Map LLM call sites and risk signals in a repo. Stdlib only, read-only.

The output is a map for the reviewer, not a verdict: every signal is a hint
that must be confirmed by reading the code.

Usage:
  scan.py [ROOT]                 whole repo
  scan.py [ROOT] --diff [BASE]   only files changed vs BASE (default HEAD) + untracked
  scan.py [ROOT] --json          machine-readable output
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

EXTS = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".java", ".kt", ".go",
        ".rb", ".cs", ".php", ".rs", ".swift", ".scala", ".sh", ".html", ".vue", ".svelte"}
SKIP_DIRS = {".git", "node_modules", "vendor", "dist", "build", "target", "out", ".next",
             "venv", ".venv", "env", "__pycache__", ".gradle", ".idea", "coverage", ".claude",
             "graphify-out", ".trash", "backup"}
MAX_BYTES = 1_000_000
MAX_PER_FILE = 3  # signals of one rule per file before collapsing

# --- call site detection ------------------------------------------------------
CALL_SITES = [
    ("sdk-import", re.compile(r"^\s*(from|import)\s+(anthropic|openai|litellm|ollama|mistralai|cohere|groq|"
                              r"google\.genai|google\.generativeai|langchain\w*|llama_index|instructor|"
                              r"pydantic_ai|dspy|boto3)\b")),
    ("sdk-import", re.compile(r"""(require\(|from\s+|import\s+)['"](@anthropic-ai/[\w-]+|openai|@google/genai|"""
                              r"""@google/generative-ai|ai|@ai-sdk/[\w-]+|langchain|@langchain/[\w-]+|ollama|"""
                              r"""@mistralai/mistralai|cohere-ai|groq-sdk|@modelcontextprotocol/[\w-]+)['"]""")),
    ("sdk-import", re.compile(r"\bimport\s+(com\.anthropic|com\.openai|dev\.langchain4j|org\.springframework\.ai|"
                              r"io\.modelcontextprotocol)\.")),
    ("sdk-call", re.compile(r"\.(messages|chat\.completions|completions|responses|embeddings|beta\.messages)"
                            r"\.(create|stream|parse|batches)\b")),
    ("sdk-call", re.compile(r"\b(generateText|streamText|generateObject|streamObject|invoke_model|converse_stream|"
                            r"converse|generate_content|generateContent|ChatClient|ChatLanguageModel)\b|"
                            r"\b\w*([Cc]hat[Mm]odel|[Cc]hatClient|model)\(?\)?\.(call|stream|generate|chat)\(")),
    ("http", re.compile(r"api\.anthropic\.com|api\.openai\.com|generativelanguage\.googleapis\.com|"
                        r"/v1/messages\b|/chat/completions\b|/v1/responses\b|openrouter\.ai|:11434\b")),
    ("cli", re.compile(r"""\b(CLAUDE_BIN|COPILOT_BIN|CODEX_BIN|GEMINI_BIN)\b|['"]claude['"]\s*,\s*\[|"""
                       r"""\bclaude\s+(-p|--print)\b|\bcodex\s+exec\b|\bgemini\s+-p\b|\bollama\s+run\b""")),
]

# --- line signals: (rule, severity hint, regex, message, only_in_llm_files) -----
LINE_SIGNALS = [
    ("SEC-05", "critical", re.compile(r"(sk-ant-[A-Za-z0-9_-]{20,}|sk-(proj-)?[A-Za-z0-9_-]{32,}|"
                                      r"AIza[0-9A-Za-z_-]{35}|xai-[A-Za-z0-9]{40,}|gsk_[A-Za-z0-9]{40,})"),
     "possible hardcoded API key", False),
    ("SEC-04", "high", re.compile(r"--yolo\b|--dangerously-skip-permissions|--allow-all-tools|bypassPermissions|"
                                  r"--full-auto\b|--dangerously-bypass"),
     "agent CLI run with all permissions", False),
    ("SEC-01", "high", re.compile(r"""(\$\{[^}]*\b(req|body|query|params?|input|user\w*|message|text|request\w*)\b|"""
                                  r"""\bf["'].*\{[^}]*\b(request|body|query|params?|input|user\w*|message|text)\b|"""
                                  r"""\+\s*(req\.|request\.|body\.|input\b|user\w*\b))""", re.I),
     "untrusted value interpolated into prompt text", True),
    ("SEC-03", "high", re.compile(r"\beval\(|new Function\(|\bexec\(|shell\s*=\s*True|os\.system\(|"
                                  r"Runtime\.getRuntime\(\)\.exec"),
     "code/shell execution in a file that calls a model: check if model output reaches it", True),
    ("SEC-03", "medium", re.compile(r"\.innerHTML\s*[+]?=|dangerouslySetInnerHTML|\bv-html\b|\|\s*safe\b|"
                                    r"insertAdjacentHTML|th:utext"),
     "raw HTML sink: model output must be escaped/sanitized", False),
    ("REL-03", "medium", re.compile(r"JSON\.parse\(|json\.loads\(|\.readValue\(|\.readTree\(|json\.Unmarshal\("),
     "JSON parsed from text: prefer native structured output + schema validation", True),
    ("REL-06", "high", re.compile(r"while\s*\(\s*true\s*\)|while\s+True\s*:|for\s*\(\s*;\s*;\s*\)|\bloop\s*\{"),
     "unbounded loop in a model file: check max steps/budget", True),
    ("OBS-01", "low", re.compile(r"(console\.(log|info|warn|error)|logger?\.(info|debug|warn|error)|log\.(info|debug|"
                                 r"warn|error)|print)\(.*\b(prompt|completion|raw|messages|response\.text|stdout)\b"),
     "prompt/response content in logs: PII and size risk", True),
    ("ARC-02", "low", re.compile(r"""['"]((claude|gemini|mistral)-[a-z0-9.-]*\d[a-z0-9.-]*|gpt-[a-z0-9.-]+|"""
                                 r"""o[134](-mini|-pro)?|llama-?[0-9][a-z0-9.-]*)['"]"""),
     "hardcoded model id: move to config", False),
]
# SEC-01 only on lines that build prompt text: a prompt-ish assignment or a bare string fragment
PROMPT_LINE = re.compile(r"\b\w*(prompt|system|instruction|content|messages?|query)\w*\s*(\+=|=|:)|^\s*[`'\"]|^\s*f[\"']", re.I)
# model id read from env/config with a literal default is already configurable
CONFIG_LINE = re.compile(r"environ|getenv|process\.env|@Value|ENV\[|config\.get|settings\.", re.I)
# shell=True with a constant command string: no model output can reach it
LITERAL_SHELL = re.compile(r"""\(\s*["'][^"'{}$%+]*["']\s*,\s*shell\s*=\s*True""")
NOT_PROMPT = re.compile(r"\b(log|logger|logToFile|console|print|throw|raise|error|err)\b", re.I)

# --- file-level absence checks (only files with a real call, not just imports) ---
FILE_CHECKS = [
    ("REL-01", "high", re.compile(r"timeout|deadline|signal\s*:", re.I), "no timeout near model call (unless a shared wrapper sets it: confirm)", False),
    ("REL-02", "medium", re.compile(r"retr(y|ies)|backoff|max_?retries", re.I),
     "no explicit retry/backoff (SDK defaults may apply: confirm)", False),
    ("COST-02", "medium", re.compile(r"max_tokens|maxTokens|max_output_tokens|max_completion_tokens|maxOutputTokens|"
                                     r"num_predict|max-turns|max_turns", re.I),
     "no output token limit (unless a shared wrapper sets it: confirm)", True),  # True = skip for CLI-only files
]

# --- repo-level checks: (rule, severity, regex over paths+content, message) -----
REPO_CHECKS = [
    ("EVAL-01", "medium", re.compile(r"(fake|mock|stub|scripted|replay)\w*\s*\w*(llm|model|claude|openai|anthropic|"
                                     r"gateway|chat|completion)", re.I),
     "no test fakes the model", "tests"),
    ("EVAL-02", "medium", re.compile(r"\b(evals?|golden|promptfoo|ragas|deepeval|inspect_ai|braintrust|langsmith|"
                                     r"llm[-_]?judge)\b", re.I),
     "no eval set / eval tooling found", "all"),
    ("OBS-02", "medium", re.compile(r"gen_ai\.|opentelemetry|langfuse|langsmith|helicone|openllmetry|"
                                    r"input_tokens|inputTokens|prompt_tokens|usage\.", re.I),
     "no token usage tracking or LLM tracing found", "all"),
    ("COST-07", "high", re.compile(r"rate.?limit|ratelimit|throttl|quota|budget|bucket4j|slowapi", re.I),
     "no rate limit / quota / budget found (unbounded consumption)", "all"),
]
CACHE_RE = re.compile(r"cache_control|cachePoint|prompt_cache|promptCache|cacheControl|CacheOptions|"
                      r"cache_read|cacheRead", re.I)
ANTHROPIC_RE = re.compile(r"anthropic", re.I)


def is_test(rel: str) -> bool:
    return bool(re.search(r"(^|/)(tests?|spec|__tests__|e2e|scenario-tests)(/|$)|[._-](test|spec)\.\w+$|Test\w*\.\w+$|"
                          r"(^|/)test_\w+\.py$", rel))


def list_files(root: Path, diff: str | None) -> list[Path]:
    if diff is not None:
        def git(*a):
            return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, check=True).stdout
        names = git("diff", "--name-only", diff).split() + git("ls-files", "--others", "--exclude-standard").split()
        top = Path(git("rev-parse", "--show-toplevel").strip())
        return sorted({top / n for n in names if (top / n).suffix in EXTS and (top / n).is_file()})
    out = []
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS and not x.startswith("brag-output")]
        out += [Path(d) / f for f in files if Path(f).suffix in EXTS]
    return sorted(out)


def redact(s: str) -> str:
    return LINE_SIGNALS[0][2].sub(lambda m: m.group(0)[:6] + "…REDACTED", s)


def scan(root: Path, diff: str | None = None) -> dict:
    root = root.resolve()
    files = list_files(root, diff)
    calls, signals, file_checks = [], [], []
    corpus_all, corpus_tests, anthropic_seen, cache_seen = [], [], False, False

    for path in files:
        if path.stat().st_size > MAX_BYTES:
            continue
        rel = os.path.relpath(path, root)
        text = path.read_text(errors="ignore")
        lines = text.splitlines()
        corpus_all.append(rel + "\n" + text)
        if is_test(rel):
            corpus_tests.append(rel + "\n" + text)
            continue  # tests feed repo checks only
        kinds = set()
        for i, line in enumerate(lines, 1):
            for kind, rx in CALL_SITES:
                if rx.search(line):
                    if kind == "sdk-import" and kind in kinds:
                        break
                    kinds.add(kind)
                    calls.append({"file": rel, "line": i, "kind": kind, "code": redact(line.strip())[:160]})
                    break
        llm_file = bool(kinds)
        anthropic_seen |= llm_file and bool(ANTHROPIC_RE.search(text))
        cache_seen |= bool(CACHE_RE.search(text))

        per_rule: dict[tuple, int] = {}
        for i, line in enumerate(lines, 1):
            for rule, sev, rx, msg, only_llm in LINE_SIGNALS:
                if only_llm and not llm_file:
                    continue
                if rule == "SEC-01" and (not PROMPT_LINE.search(line) or NOT_PROMPT.search(line)):
                    continue
                if rule == "ARC-02" and (path.suffix in {".html", ".md"} or CONFIG_LINE.search(line)):
                    continue
                if rule == "SEC-03" and LITERAL_SHELL.search(line):
                    continue
                if rx.search(line):
                    n = per_rule[(rule, msg)] = per_rule.get((rule, msg), 0) + 1
                    if n <= MAX_PER_FILE:
                        signals.append({"rule": rule, "severity": sev, "file": rel, "line": i, "message": msg,
                                        "code": redact(line.strip())[:160]})
        for (rule, msg), n in per_rule.items():
            if n > MAX_PER_FILE:
                signals.append({"rule": rule, "severity": "info", "file": rel, "line": 0,
                                "message": f"+{n - MAX_PER_FILE} more of: {msg}", "code": ""})

        if kinds - {"sdk-import"}:
            cli_only = kinds <= {"cli", "sdk-import"}
            for rule, sev, rx, msg, skip_cli in FILE_CHECKS:
                if skip_cli and cli_only:
                    continue
                if not rx.search(text):
                    file_checks.append({"rule": rule, "severity": sev, "file": rel, "message": msg})

    repo_checks = []
    if diff is None and calls:
        all_text, test_text = "\n".join(corpus_all), "\n".join(corpus_tests)
        for rule, sev, rx, msg, scope in REPO_CHECKS:
            if not rx.search(test_text if scope == "tests" else all_text):
                repo_checks.append({"rule": rule, "severity": sev, "message": msg})
        if anthropic_seen and not cache_seen:
            repo_checks.append({"rule": "COST-03", "severity": "medium",
                                "message": "Anthropic used but no prompt caching (cache_control) found"})

    return {"root": str(root), "mode": "diff" if diff is not None else "full", "files_scanned": len(files),
            "call_sites": calls, "signals": signals, "file_checks": file_checks, "repo_checks": repo_checks}


def to_markdown(r: dict) -> str:
    out = [f"# AI scan: {r['root']}", "",
           f"Mode: {r['mode']} · files scanned: {r['files_scanned']} · call sites: {len(r['call_sites'])} · "
           f"signals: {len(r['signals'])} · file checks: {len(r['file_checks'])} · repo checks: {len(r['repo_checks'])}",
           "", "Hints only. Confirm each one in the code before reporting it.", "", "## Call sites"]
    if not r["call_sites"]:
        out.append("None found. If the project calls models, look for wrappers the patterns missed.")
    out += [f"- `{c['file']}:{c['line']}` [{c['kind']}] `{c['code']}`" for c in r["call_sites"]]
    out += ["", "## Line signals"]
    out += [f"- {s['rule']} ({s['severity']}) `{s['file']}:{s['line']}` {s['message']}"
            + (f" — `{s['code']}`" if s["code"] else "") for s in r["signals"]] or ["None."]
    out += ["", "## File checks (absent in files with model calls)"]
    out += [f"- {c['rule']} ({c['severity']}) `{c['file']}` {c['message']}" for c in r["file_checks"]] or ["None."]
    if r["mode"] == "full":
        out += ["", "## Repo checks"]
        out += [f"- {c['rule']} ({c['severity']}) {c['message']}" for c in r["repo_checks"]] or ["None."]
    return "\n".join(out) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", nargs="?", default=".")
    ap.add_argument("--diff", nargs="?", const="HEAD", default=None, metavar="BASE")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        r = scan(Path(a.root), a.diff)
    except subprocess.CalledProcessError as e:
        print(f"git failed: {e.stderr.strip()}", file=sys.stderr)
        return 2
    print(json.dumps(r, indent=2) if a.json else to_markdown(r), end="" if not a.json else "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
