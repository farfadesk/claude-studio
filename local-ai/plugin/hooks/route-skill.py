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
SHORTLIST = 5  # the expected skill is in the top 5 for 31/37 trigger cases (top 3: 30, top 12: 33)
MAX_CHARS = 20000  # ~5k tokens of SKILL.md; the rest stays readable on disk
# Never routed: CLAUDE.md replaces these (grilling over brainstorming/writing-plans), or they are always-on.
EXCLUDE = {"using-superpowers", "brainstorming", "writing-plans", "ponytail", "ponytail-help", "grill-me"}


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
    """Embeddings shortlist the k closest skills; the loaded chat model picks one or none, the way
    Claude reads the skill listing, but on a short list it can actually handle."""
    rules, ruled = claude_rules()
    # a rule may name an agent (`reverse-engineer`): its skill (reverse-engineer-anything) stands in
    short = ranked[:k] + [r for r in ranked[k:] if any(r[1].split(":")[-1].startswith(x) for x in ruled)]
    options = "\n".join("- %s: %s" % (n, frontmatter(f.read_text(encoding="utf-8", errors="replace"))
                                      .get("description", "")[:500]) for _, n, f in short)
    names = [n for _, n, _ in short] + ["none"]
    body = {
        "model": CHAT_MODEL,
        "messages": [
            {"role": "system", "content":
             "You route a developer's request to at most one skill, or none.\n"
             "Step 1: if the request is a question about a concept, an explanation, or a small clear "
             "edit (rename, one value, one label, one line, one test), answer none, even when a skill "
             "covers the topic.\n"
             "Step 2: otherwise pick the skill whose description says it should be used for this "
             "request; these routing rules from the user's CLAUDE.md come first:\n%s\n"
             "Answer none when no description fits. Reply with JSON only." % rules},
            {"role": "user", "content": "Request:\n%s\n\nSkills:\n%s" % (prompt[:2000], options)}],
        "response_format": {"type": "json_schema", "json_schema": {"name": "route", "strict": True, "schema": {
            "type": "object", "properties": {"skill": {"type": "string", "enum": names}},
            "required": ["skill"]}}},
        "temperature": 0, "max_tokens": 600, "reasoning_effort": os.environ.get("IA_LOCALE_ROUTER_EFFORT", "low")}  # medium: +2/58, 2.5x slower, empty answers
    req = urllib.request.Request(BASE + "/v1/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json", "Authorization": "Bearer lmstudio"})
    with urllib.request.urlopen(req, timeout=120) as r:
        text = json.load(r)["choices"][0]["message"]["content"]
    pick = json.loads(text[text.find("{"):text.rfind("}") + 1]).get("skill")
    return next(((s, n, f) for s, n, f in short if n == pick), None)


def hook():
    data = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
    prompt = (data.get("prompt") or "").strip()
    if not prompt or prompt.startswith("/"):  # slash commands pick their own skill
        return
    try:
        hit = choose(prompt, route(prompt, index()))
    except Exception:  # LM Studio down, no embedding model, unparsable answer: fail open
        return
    if not hit:
        return
    score, name, path = hit
    body = path.read_text(encoding="utf-8", errors="replace")
    if len(body) > MAX_CHARS:
        body = body[:MAX_CHARS] + "\n\n[truncated: Read %s for the rest]" % path
    ctx = ("[IA locale skill router] The skill `%s` fits this request (similarity %.2f). Apply its "
           "instructions below; its other files are in %s.\n\n%s" % (name, score, path.parent, body))
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": ctx}}))


def evaluate():
    """Same pass rule as tests/run-triggers: a positive needs an expected skill, a negative must not
    route to any tracked (studio-* or expected-somewhere) skill nor to an avoided one."""
    cases = json.loads((STUDIO / "tests" / "triggers.json").read_text(encoding="utf-8"))["cases"]
    tracked = {e for c in cases for e in c["expect"]}
    idx = index()
    qvecs = embed(["search_query: " + c["prompt"] for c in cases])
    ok = 0
    for c, q in zip(cases, qvecs):
        ranked = route(c["prompt"], idx, q)
        try:
            hit = choose(c["prompt"], ranked)
        except Exception as e:  # count as no pick, but show why
            print("     %s: chooser error %s" % (c["id"], e))
            hit = None
        pick = hit[1] if hit else None
        if c["expect"]:
            passed = pick in c["expect"]
        else:
            passed = pick is None or not (pick.startswith("studio-") or pick in tracked)
        passed = passed and pick not in c.get("avoid", [])
        ok += passed
        print("%-4s %-26s pick=%-28s shortlist=%s  expect=%s" % (
            "PASS" if passed else "FAIL", c["id"], pick, ",".join(n for _, n, _ in ranked[:SHORTLIST]),
            ",".join(c["expect"]) or "none"))
    print("\n%d/%d cases pass (chooser %s, embeddings %s, %d skills)" % (ok, len(cases), CHAT_MODEL, MODEL, len(idx)))
    return 0 if ok == len(cases) else 1


if __name__ == "__main__":
    sys.exit(evaluate() if "--eval" in sys.argv else hook())
