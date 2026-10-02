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
