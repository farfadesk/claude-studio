#!/usr/bin/env python3
"""IA locale: pick the skill that fits the prompt and inject it (UserPromptSubmit hook).

Small local models ignore the skill listing (gpt-oss-20b called Skill 0/7 times), so this
routes deterministically: the prompt and each skill description are embedded by LM Studio
(local), and the closest skill's SKILL.md is added to the context before the model answers.
Fails open: if LM Studio or the embedding model is unreachable, nothing is injected.

  route-skill.py            hook mode (reads the hook JSON on stdin)
  route-skill.py --eval     score the router on tests/triggers.json (no LLM needed)
"""
import hashlib
import json
import math
import os
import re
import sys
import urllib.request
from pathlib import Path

HOME = Path.home()
STUDIO = HOME / "claude-studio"
BASE = os.environ.get("IA_LOCALE_LMSTUDIO_URL", "http://localhost:1234").rstrip("/")
URL = BASE + "/v1/embeddings"
MODEL = os.environ.get("IA_LOCALE_EMBED_MODEL", "text-embedding-nomic-embed-text-v2-moe")
CHAT_MODEL = os.environ.get("ANTHROPIC_MODEL", "openai/gpt-oss-20b")  # the model IA locale already runs
CACHE = HOME / ".ia-locale" / "skill-embeddings.json"
SHORTLIST = 6  # the expected skill is in the top 5 for 31/37 trigger cases (top 3: 30, top 12: 33)
MAX_SKILLS = 3  # skills injected for one prompt (multi-domain tasks); they share MAX_CHARS
MAX_CHARS = 20000  # ~5k tokens of SKILL.md; the rest stays readable on disk
# Never routed: CLAUDE.md replaces these (grilling over brainstorming/writing-plans), or they are always-on.
EXCLUDE = {"using-superpowers", "brainstorming", "writing-plans", "ponytail", "ponytail-help", "grill-me",
           "impeccable"}  # impeccable: only when the user asks for it (CLAUDE.md)


def frontmatter(text):
    m = re.match(r"^---\s*\n(.*?)\n---", text, re.S)
    fields, key = {}, None
    for line in (m.group(1).splitlines() if m else []):
        kv = re.match(r"^([A-Za-z_-]+):\s*(.*)$", line)
        if kv:
            key, val = kv.group(1), kv.group(2).strip()
            fields[key] = "" if val in (">", "|", ">-", "|-") else val.strip("'\"")
        elif key and line.startswith((" ", "\t")):
            fields[key] = (fields[key] + " " + line.strip()).strip()
    return fields


def skills():
    """name -> SKILL.md path: studio + vendored skills, IA locale skills, and curated plugins' skills."""
    found = {}
    for root in (HOME / ".claude" / "skills", STUDIO / "local-ai" / "plugin" / "skills"):
        for f in root.glob("*/SKILL.md"):
            found[f.parent.name] = f
    plugins_yaml = STUDIO / "registry" / "plugins.yaml"
    curated = re.findall(r"-\s*id:\s*([\w.-]+)@", plugins_yaml.read_text(encoding="utf-8")) if plugins_yaml.exists() else []
    for plugin in curated:
        newest = {}
        for f in (HOME / ".claude" / "plugins" / "cache").glob("*/%s/*/skills/*/SKILL.md" % plugin):
            if f.parent.name not in newest or f.stat().st_mtime > newest[f.parent.name].stat().st_mtime:
                newest[f.parent.name] = f
        for name, f in newest.items():
            found.setdefault(name, f)
    return {n: f for n, f in found.items() if n not in EXCLUDE}


def embed(texts):
    body = json.dumps({"model": MODEL, "input": texts}).encode()
    req = urllib.request.Request(URL, body, {"Content-Type": "application/json",
                                             "Authorization": "Bearer lmstudio"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return [d["embedding"] for d in json.load(r)["data"]]


def cos(a, b):
    return sum(x * y for x, y in zip(a, b)) / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


def chunks(name, desc):
    """A description mixes several triggers; embed each sentence and quoted trigger phrase on its own.
    Exclusion sentences ("Not for ...") are dropped: they would attract exactly the wrong prompts."""
    quoted = re.findall(r"[\"“«]([^\"”»]{3,80})[\"”»]", desc)
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+", desc) if len(s.strip()) > 15]
    keep = [s for s in sentences if not re.match(r"(Not for|Not needed|Skip|Do not|Don't)\b", s, re.I)]
    return ["%s: %s" % (name, desc[:300])] + keep + quoted


def index():
    """[(name, path, [vectors])], embeddings cached by text hash."""
    docs = {}
    for name, f in skills().items():
        fm = frontmatter(f.read_text(encoding="utf-8", errors="replace"))
        docs[name] = (f, ["search_document: " + c for c in chunks(name, fm.get("description", ""))])
    try:
        cache = json.loads(CACHE.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cache = {}
    vectors = cache.get("vectors", {}) if cache.get("model") == MODEL else {}
    h = lambda t: hashlib.sha1(t.encode()).hexdigest()
    texts = {h(t): t for _, ts in docs.values() for t in ts}
    missing = [k for k in texts if k not in vectors]
    for i in range(0, len(missing), 256):
        batch = missing[i:i + 256]
        vectors.update(zip(batch, embed([texts[k] for k in batch])))
    if missing:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_text(json.dumps({"model": MODEL, "vectors": {k: vectors[k] for k in texts}}), encoding="utf-8")
    return [(n, f, [vectors[h(t)] for t in ts]) for n, (f, ts) in docs.items()]


def route(prompt, idx, qvec=None):
    qvec = qvec or embed(["search_query: " + prompt])[0]
    return sorted(((max(cos(qvec, v) for v in vs), n, f) for n, f, vs in idx), reverse=True)


def claude_rules():
    """The routing lines of CLAUDE.md (grilling before projects, "Use without being asked") and the
    skills they name: those skills are always candidates, so the rules hold without restating them here."""
    try:
        text = (HOME / ".claude" / "CLAUDE.md").read_text(encoding="utf-8")
    except OSError:
        return "", set()
    lines = [l.strip() for l in text.splitlines()
             if "grilling" in l and "skill first" in l or "Use without being asked" in l]
    return "\n".join(lines), set(re.findall(r"`([\w:-]+)`", " ".join(lines)))


def choose(prompt, ranked, k=SHORTLIST):
    """Embeddings shortlist the k closest skills; the loaded chat model keeps every one that applies
    (0 to MAX_SKILLS, for tasks that span domains), the way Claude reads the skill listing, but on a
    short list it can actually handle."""
    rules, ruled = claude_rules()
    # a rule may name an agent (`reverse-engineer`): its skill (reverse-engineer-anything) stands in
    short = ranked[:k] + [r for r in ranked[k:] if any(r[1].split(":")[-1].startswith(x) for x in ruled)]
    options = "\n".join("- %s: %s" % (n, frontmatter(f.read_text(encoding="utf-8", errors="replace"))
                                      .get("description", "")[:500]) for _, n, f in short)
    names = [n for _, n, _ in short]
    body = {
        "model": CHAT_MODEL,
        "messages": [
            {"role": "system", "content":
             "You route a developer's request to the skills it needs: none, one, or up to %d when the "
             "task spans several domains (e.g. a shop with a custom design needs both the e-commerce "
             "and the design skill).\n"
             "Step 1: return an empty list, even when a skill covers the topic, if the request is a "
             "question about a concept, an explanation, a single compiler error, a short standalone "
             "script, or a small clear edit (rename, change one value or duration, add one field, one "
             "attribute, one label, one line, one test).\n"
             "Step 2: otherwise keep each skill whose description says it should be used for this "
             "request, most important first; these routing rules from the user's CLAUDE.md come first:\n"
             "%s\nWhen a method skill applies (debugging, TDD, review, grilling), also keep the domain "
             "skill of what is worked on (firmware -> hardware, shop -> e-commerce). Do not add a skill "
             "only because it is related. Reply with JSON only." % (MAX_SKILLS, rules)},
            {"role": "user", "content": "Request:\n%s\n\nSkills:\n%s" % (prompt[:2000], options)}],
        "response_format": {"type": "json_schema", "json_schema": {"name": "route", "strict": True, "schema": {
            "type": "object", "required": ["skills"], "properties": {"skills": {
                "type": "array", "maxItems": MAX_SKILLS, "items": {"type": "string", "enum": names}}}}}},
        # medium reasoning: +2/58 on the one-skill router but 2.5x slower, with empty answers
        "temperature": 0, "max_tokens": 1500,  # reasoning comes first; 600 left some answers empty
        "reasoning_effort": os.environ.get("IA_LOCALE_ROUTER_EFFORT", "low")}
    req = urllib.request.Request(BASE + "/v1/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json", "Authorization": "Bearer lmstudio"})
    with urllib.request.urlopen(req, timeout=120) as r:
        text = json.load(r)["choices"][0]["message"]["content"]
    picks = json.loads(text[text.find("{"):text.rfind("}") + 1]).get("skills") or []
    by_name = {n: (s, n, f) for s, n, f in short}
    return [by_name[p] for p in dict.fromkeys(picks) if p in by_name][:MAX_SKILLS]


def agents_preloading():
    """skill -> agent whose frontmatter `skills:` list preloads it (the agent owns that skill's tools)."""
    owners = {}
    for f in (HOME / ".claude" / "agents").glob("*.md"):
        m = re.match(r"^---\s*\n(.*?)\n---", f.read_text(encoding="utf-8", errors="replace"), re.S)
        block = re.search(r"^skills:\s*\n((?:\s+-\s*\S+\s*\n?)+)", m.group(1), re.M) if m else None
        for skill in re.findall(r"-\s*(\S+)", block.group(1)) if block else []:
            owners.setdefault(skill, f.stem)
    return owners


# Local models explain instead of acting ("run `dir /s *.exe`"); every Local turn gets this, skill or not.
AUTONOMY = ("[IA locale] Work as an autonomous agent: do the task yourself with your tools (Bash or PowerShell, "
            "Glob, Grep, Read, Edit, Write, Agent) and keep going until it is done. Never tell the user to run a "
            "command or open a file you can run or open yourself; run it and use the result. Paths the user gives "
            "are real: list and read them (find files by name with Glob or Get-ChildItem; Grep searches inside "
            "file contents and finds nothing in binaries). Ask only for a decision that is truly the user's (taste, money, "
            "something destructive); for anything else pick the sensible default and say which.")


def delegation(names, owners):
    return ["Delegate this to the `%s` agent now (Agent tool, subagent_type \"%s\"): it preloads `%s` and has "
            "the tools it needs, which you do not." % (owners[n], owners[n], n) for n in names if n in owners]


def hook():
    data = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
    prompt = (data.get("prompt") or "").strip()
    if not prompt:
        return
    owners = agents_preloading()
    if prompt.startswith("/"):  # a slash command loads its own skill: no routing, but act and delegate
        command = prompt[1:].split()[0].split(":")[-1] if len(prompt) > 1 else ""
        out = [AUTONOMY] + delegation([command], owners)
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                                 "additionalContext": "\n".join(out)}}))
        return
    try:
        hits = choose(prompt, route(prompt, index()))
    except Exception:  # LM Studio down, no embedding model, unparsable answer: routing fails open
        hits = []
    parts = []
    budget = MAX_CHARS // max(len(hits), 1)  # several skills share the context budget
    for _, name, path in hits:
        if name in owners:  # its tools live in that agent (e.g. REA's MCP server): hand the task over
            continue
        body = path.read_text(encoding="utf-8", errors="replace")
        if len(body) > budget:
            body = body[:budget] + "\n\n[truncated: Read %s for the rest]" % path
        parts.append("## Skill `%s` (other files in %s)\n\n%s" % (name, path.parent, body))
    out = [AUTONOMY] + delegation([n for _, n, _ in hits], owners)
    if hits:
        out.append("[IA locale skill router] This request needs %s." % ", ".join("`%s`" % n for _, n, _ in hits))
    ctx = ("\n".join(out) + "\n\n" + "\n\n".join(parts)).strip()
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": ctx}}))


def evaluate():
    """Same pass rule as tests/run-triggers, on tests/triggers.json plus local-ai/router-cases.json:
    a positive needs an expected skill (and every `expect_all` one), a negative must not route to any
    tracked (studio-* or expected-somewhere) skill, and no case may route to an avoided one."""
    cases = json.loads((STUDIO / "tests" / "triggers.json").read_text(encoding="utf-8"))["cases"]
    extra = STUDIO / "local-ai" / "router-cases.json"
    if extra.exists():
        cases += json.loads(extra.read_text(encoding="utf-8"))["cases"]
    if len(sys.argv) > 2:  # --eval id1,id2: rerun only these
        cases = [c for c in cases if c["id"] in sys.argv[2].split(",")]
    tracked = {e for c in cases for e in c["expect"] + c.get("expect_all", [])}
    idx = index()
    qvecs = embed(["search_query: " + c["prompt"] for c in cases])
    ok = 0
    for c, q in zip(cases, qvecs):
        ranked = route(c["prompt"], idx, q)
        try:
            picks = [n for _, n, _ in choose(c["prompt"], ranked)]
        except Exception as e:  # count as no pick, but show why
            print("     %s: chooser error %s" % (c["id"], e))
            picks = []
        if c["expect"] or c.get("expect_all"):
            passed = (not c["expect"] or any(p in c["expect"] for p in picks)) and \
                all(e in picks for e in c.get("expect_all", []))
        else:
            passed = not any(p.startswith("studio-") or p in tracked for p in picks)
        passed = passed and not any(p in c.get("avoid", []) for p in picks)
        ok += passed
        print("%-4s %-26s picks=%-40s expect=%s%s" % (
            "PASS" if passed else "FAIL", c["id"], ",".join(picks) or "-", ",".join(c["expect"]) or "none",
            (" all=" + ",".join(c["expect_all"])) if c.get("expect_all") else ""))
    print("\n%d/%d cases pass (chooser %s, embeddings %s, %d skills)" % (ok, len(cases), CHAT_MODEL, MODEL, len(idx)))
    return 0 if ok == len(cases) else 1


if __name__ == "__main__":
    sys.exit(evaluate() if "--eval" in sys.argv else hook())
