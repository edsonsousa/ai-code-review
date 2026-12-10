"""Run: python3 scripts/test_scan.py"""
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from scan import scan, to_markdown  # noqa: E402

FAKE_KEY = "sk-ant-" + "a" * 30

with tempfile.TemporaryDirectory() as t:
    r = Path(t)
    (r / "src").mkdir()
    (r / "node_modules/x").mkdir(parents=True)
    (r / "src/llm.js").write_text(f"""import Anthropic from '@anthropic-ai/sdk';
const client = new Anthropic({{ apiKey: '{FAKE_KEY}' }});
export async function ask(req) {{
  let prompt = `Answer the user: ${{req.body.question}}`;
  console.log(`[llm] failed ${{req.body.question}}`);
  const msg = await client.messages.create({{ model: 'claude-sonnet-5-5', messages: [{{ role: 'user', content: prompt }}] }});
  return JSON.parse(msg.content[0].text);
}}
""")
    (r / "src/agent.py").write_text("""import openai
def run(c):
    while True:
        r = c.chat.completions.create(model=M, messages=[], max_tokens=100, timeout=30)
""")
    (r / "src/fp.py").write_text("""import anthropic
LOCK = "claude-lock.json"
MODEL = os.environ.get("MODEL", "claude-sonnet-5-5")
subprocess.run("pkill Xvfb", shell=True)
""")
    (r / "src/view.html").write_text("<script>el.innerHTML = reply;</script>\n<p>claude-sonnet-5-5</p>")
    (r / "src/cli.sh").write_text("copilot -p \"$x\" --yolo\nclaude -p \"$(cat p.md)\"\n")
    (r / "node_modules/x/i.js").write_text("client.messages.create({})")
    rep = scan(r)
    md = to_markdown(rep)

files = {c["file"] for c in rep["call_sites"]}
assert files == {"src/llm.js", "src/agent.py", "src/cli.sh", "src/fp.py"}, files  # node_modules skipped
rules = {(s["rule"], s["file"]) for s in rep["signals"]}
assert ("SEC-05", "src/llm.js") in rules
assert FAKE_KEY not in md and "REDACTED" in md, "secrets must be redacted"
assert ("SEC-01", "src/llm.js") in rules
assert not any(s["rule"] == "SEC-01" and s["line"] == 5 for s in rep["signals"]), "log lines are not prompts"
assert ("REL-03", "src/llm.js") in rules
assert ("REL-06", "src/agent.py") in rules
assert ("SEC-03", "src/view.html") in rules
assert ("SEC-04", "src/cli.sh") in rules
assert ("ARC-02", "src/llm.js") in rules and ("ARC-02", "src/view.html") not in rules
assert not any(s["file"] == "src/fp.py" for s in rep["signals"]), [s for s in rep["signals"] if s["file"] == "src/fp.py"]
checks = {(c["rule"], c["file"]) for c in rep["file_checks"]}
assert ("REL-01", "src/llm.js") in checks and ("COST-02", "src/llm.js") in checks
assert ("REL-01", "src/agent.py") not in checks and ("COST-02", "src/agent.py") not in checks
assert ("COST-02", "src/cli.sh") not in checks, "CLI calls have no max_tokens flag"
repo = {c["rule"] for c in rep["repo_checks"]}
assert {"EVAL-01", "EVAL-02", "OBS-02", "COST-07", "COST-03"} <= repo, repo

# diff mode: only changed/untracked files, no repo checks
with tempfile.TemporaryDirectory() as t:
    r = Path(t)
    git = lambda *a: subprocess.run(["git", "-C", t, *a], check=True, capture_output=True)  # noqa: E731
    git("init", "-q")
    (r / "old.py").write_text("import openai\nopenai.chat.completions.create()\n")
    git("add", ".")
    git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "x")
    (r / "new.py").write_text("import anthropic\nc.messages.create(max_tokens=1)\n")
    rep = scan(r, "HEAD")
    assert {c["file"] for c in rep["call_sites"]} == {"new.py"}, rep["call_sites"]
    assert rep["mode"] == "diff" and rep["repo_checks"] == []

print("ok")

# every rule the scanner can emit exists in the checklist; frontmatter follows the Agent Skills spec
import re  # noqa: E402
root = Path(__file__).parent.parent
emitted = set(re.findall(r'"((?:SEC|REL|COST|OBS|EVAL|PRM|ARC)-\d+)"', (root / "scripts/scan.py").read_text()))
defined = set(re.findall(r"^\| ((?:SEC|REL|COST|OBS|EVAL|PRM|ARC)-\d+) \|", (root / "references/checklist.md").read_text(), re.M))
assert emitted <= defined, emitted - defined
fm = (root / "SKILL.md").read_text().split("---")[1]
name = re.search(r"^name: (.+)$", fm, re.M).group(1)
desc = re.search(r"^description: (.+)$", fm, re.M).group(1)
assert name == "ai-code-review" and re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", name) and len(desc) <= 1024
assert len((root / "SKILL.md").read_text().splitlines()) < 500
print("ok: rules and frontmatter")

# README rule list stays in sync with the checklist
readme = set(re.findall(r"^- \[((?:SEC|REL|COST|OBS|EVAL|PRM|ARC)-\d+)\]", (root / "README.md").read_text(), re.M))
assert readme == defined, f"README missing {defined - readme}, extra {readme - defined}"
print("ok: README rules")

# docs/rules has one section per checklist rule, and every README link hits a real anchor
def slug(h):  # GitHub heading anchor
    return re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-")
anchors, documented = set(), set()
for f in (root / "docs/rules").glob("*.md"):
    for h in re.findall(r"^### (.+)$", f.read_text(), re.M):
        anchors.add(f"docs/rules/{f.name}#{slug(h)}")
        documented.add(h.split()[0])
assert documented == defined, f"docs/rules missing {defined - documented}, extra {documented - defined}"
links = set(re.findall(r"^- \[[A-Z]+-\d+\]\(([^)]+)\)", (root / "README.md").read_text(), re.M))
assert links <= anchors, f"broken README links {links - anchors}"
print("ok: docs/rules")
rd = (root / "README.md").read_text()
for area, n in re.findall(r"<b>([A-Z]+) — [^<]+</b> \((\d+) rules\)", rd):
    assert int(n) == sum(1 for d in defined if d.startswith(area + "-")), f"README count for {area}"
assert f"{len(defined)} rules in 7 areas" in rd, "README total"
print("ok: README counts")
