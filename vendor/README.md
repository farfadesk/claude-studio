# Vendored third-party capabilities

Third-party skills and agents that the studio ships alongside its own.
`install.sh` links every `vendor/*/skills/<name>/` and `vendor/*/agents/*.md`
into `~/.claude/`, exactly like the studio's own `skills/` and `agents/`.
A vendored skill whose name collides with an existing studio skill is skipped.

Never edit vendored files in place: re-sync from upstream, then re-check.

| Dir | Upstream | License | Pinned | What is kept |
|---|---|---|---|---|
| `ecc/` | [affaan-m/ECC](https://github.com/affaan-m/ECC) | MIT (`ecc/LICENSE`) | `ef648e0` (2026-10-02) | 22 agents and 42 skills matching the studio domains (web/React/TS, Python, Kotlin/Android, C++, security, QA, SEO, deploy). **No hooks, rules, commands or install scripts**: evaluated 2026-10-02, its 24 hook groups would compete with `hooks/guard.py` and CLAUDE.md. |
| `img2threejs/` | [img2threejs/img2threejs](https://github.com/img2threejs/img2threejs) | Apache-2.0 | git submodule `6e60b5e` | Whole repo (skill at the root, `forge/` pipeline scripts). Optional domain plugins via the `img2` harness are **not** installed. |
| `gsap/` | [greensock/gsap-skills](https://github.com/greensock/gsap-skills) | MIT (`gsap/LICENSE`; the GSAP library itself has GreenSock's own license, check it per project) | `aed9cfd` (2026-10-03) | All 8 skills: gsap-core, -timeline, -scrolltrigger, -plugins, -utils, -react, -frameworks, -performance. Pure markdown, no scripts or network. Their descriptions push GSAP for React animation; the studio's technology ladder (studio-design §7: CSS → WAAPI → Motion → GSAP → WebGL) still decides. |
| `lottie/` | [diffusionstudio/lottie](https://github.com/diffusionstudio/lottie) | MIT (`lottie/LICENSE`) | `3c72912` (2026-10-03) | `text-to-lottie` with its references and evals. **Local patch**: `references/player-contract.md` pins the player template (`npx degit diffusionstudio/lottie#3c72912`) instead of pulling `main` at use time; re-apply after any re-sync. |
| `brag/` | [latent-spaces/brag](https://github.com/latent-spaces/brag) | MIT (`brag/LICENSE`) | `cb89b9f` (2026-10-03) | `brag-slim` only: one SKILL.md that turns a project or a URL into a launch video with the tools on the machine (needs ffmpeg + a headless browser). The full `brag` skill is **not** installed: it runs `npx hyperframes` unpinned and bundles third-party music; on Opus 5.5 it hands off to brag-slim anyway. Use it per video project, like HyperFrames (registry/sources.yaml). |
| `rea/` | [morluto/rea](https://github.com/morluto/rea) | MIT (`rea/LICENSE`) | `ed084b3` (2026-10-11) | `reverse-engineer-anything` and its 6 references, preloaded only by the studio agent `reverse-engineer`, whose inline MCP server runs `npx -y rea-agents@6.4.0 mcp`: bump the skill and that version together. **Not used**: `rea-agents setup` (it rewrites the MCP config of every agent it detects: Claude Code, Codex, Cursor…) and the repo's maintainer skills (`rea-changelog-update`, `rea-tool-design`). No telemetry found in the server source on 2026-10-11 (search, not a full audit). |
| `mattpocock/` | [mattpocock/skills](https://github.com/mattpocock/skills) | MIT (`mattpocock/LICENSE`) | `d81f3a1` (2026-10-03) | `grilling` (relentless interview in rounds, recommended answer per question, sub-agents fetch facts) and `grill-me` (user-only `/grill-me` entry that calls `grilling`). The other 25 skills of the plugin are **not** installed: they duplicate studio/ECC skills (tdd, code-review, research, implement…). Codex `agents/openai.yaml` files dropped. |
| `motionmaxxing/` | [Tejashmakwana/motionmaxxing](https://github.com/Tejashmakwana/motionmaxxing) | Apache-2.0 (`motionmaxxing/LICENSE`) | `8c8ec0f` (2026-10-06) | `motionmaxxing` skill: direct and build motion-graphics films in HTML/GSAP, with scripted honesty gates (`scripts/look.py`, `lint.mjs`) and a seek-safe GSAP runtime. Kept: SKILL.md, `references/`, `scripts/`, `runtime/`, `library/`, `taste/`, `templates/`, `studies/`. **Dropped** `docs/` (19 MB) and `examples/`. Needs Node 22+, Python 3.9+, ffmpeg, Chrome; ElevenLabs voice and Codex imagegen are optional. Overlaps brag-slim and studio-design; studio-design keeps brand/anti-generic precedence. |
| `anatomy/` | [wheresryan22/anatomy](https://github.com/wheresryan22/anatomy) | MIT (`anatomy/LICENSE`) | `bc943e4` (2026-10-14) | `anatomy` skill: crafted interactive isometric SVG figures of physical machines that explain an idea, optional WebGL shaders. Kept: SKILL.md, `kit/`, `references/`, `scripts/`, SECURITY.md. **Dropped** `examples/` (10 MB), `evals/`, `tests/`, Codex `agents/`. Needs Node 20.10+ and Chrome for the checks. Its description is pushy and can collide with the `diagram-design` plugin. `scripts/publish.mjs` force-pushes to the user's own fork only when asked. |
| `anydoc/` | [firecrawl/anydoc](https://github.com/firecrawl/anydoc) | MIT (`anydoc/LICENSE`) | `261fc25` / npm `@firecrawl/anydoc@0.2.4` (2026-10-01) | `convert-documents-to-markdown` skill only: one SKILL.md that runs the anydoc CLI (doc/docx/ppt/xls/odf/rtf/epub/pdf/csv → Markdown). **Local patch**: version pinned to `@0.2.4` and `--ocr hosted` forbidden without the owner's go-ahead (it uploads the document to Firecrawl). Re-apply after any re-sync. Needs Node 20+; `npx` fetches a prebuilt binary on first run. Anthropic's `pdf`/`docx`/`xlsx`/`pptx` skills overlap; this is a fast single-command read path. |

## Local patches (2026-10-15 coherence pass)

Re-apply after any re-sync from upstream. Why: the 2026-10-15 audit found skills and agents
claiming the same requests or contradicting CLAUDE.md (see docs/ai/STATE.md).

- `gsap/` (core, frameworks, react, scrolltrigger, timeline) and `ecc/` `motion-*`: descriptions no
  longer "recommend" a library; they apply once it is chosen (studio-design picks it).
- `lottie/` text-to-lottie: "product promos" removed; only when the deliverable is Lottie JSON.
- `brag/` brag-slim: `disable-model-invocation: true` (only `/brag-slim`; motionmaxxing owns launch films).
- `anatomy/`: catch-all wording ("even if they never say isometric") replaced by a scope and
  "Not for architecture/flow/data diagrams (diagram-design) or charts (dataviz)".
- `anydoc/`: "Not for creating/editing office files or PDFs Read can open" (plus the earlier pin).
- `ecc/` verification-loop, production-audit, browser-qa: "studio-qa owns readiness checks";
  accessibility: native-first, "Not for React (frontend-a11y) or full audits (studio-qa)";
  search-first: researcher-agent claim dropped, "load studio-library first";
  deep-research: Firecrawl/Exa replaced by native WebSearch/WebFetch (owner declined those MCPs);
  tdd-workflow: missing `scripts/setup-package-manager.js` step replaced, 80% target replaced by
  the project's own target.
- `ecc/agents`: "MUST BE USED", "Use PROACTIVELY", "Automatically activated" removed from 16
  descriptions; security-reviewer scoped to code-level vulnerabilities; e2e-runner no longer
  runs `npm install -g agent-browser`.
- 2026-10-15 token pass: descriptions shortened (same trigger words and "Not for X (use Y)" lines)
  for anatomy, motionmaxxing, gsap-core, text-to-lottie and `ecc/` browser-qa, accessibility,
  git-workflow, deep-research, motion-advanced, motion-foundations. Why: Claude Code caps the skill
  listing (`skillListingBudgetFraction`) and silently drops descriptions past the budget.

## ECC selection

Agents: architect, planner, code-reviewer, code-explorer, typescript-reviewer,
react-reviewer, python-reviewer, kotlin-reviewer, kotlin-build-resolver,
cpp-reviewer, cpp-build-resolver, security-reviewer, database-reviewer,
performance-optimizer, a11y-architect, e2e-runner, build-error-resolver,
refactor-cleaner, silent-failure-hunter, tdd-guide, seo-specialist, doc-updater.

Skills: see `ecc/skills/`. Left out on purpose: domain packs the studio does
not use (Go, Rust, Java/Spring, PHP/Laravel, .NET, Swift, healthcare,
finance, trading, homelab/network), ECC self-management (configure-ecc,
continuous-learning, hookify-rules…), and skills that duplicate a studio
skill (frontend-design-direction, design-system, security-review).

Known leftovers: `tdd-workflow` mentions `scripts/setup-package-manager.js`
from the ECC repo (not vendored; ignore that step). Several ECC agents say
"MUST BE USED" / "proactively" in their description; the subagent policy in
CLAUDE.md still decides when to spawn them.

To refresh: clone upstream, re-copy the same list, review the diff, bump the pinned commit here.
