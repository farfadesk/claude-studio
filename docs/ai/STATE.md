# State: claude-studio

## Goal
A personal development studio for Claude Code that behaves the same on macOS
and Windows: always-loaded rules, domain skills, agents, a guard against
destructive actions, and a registry that shows what is really installed.

## Constraints
- Talk to the owner in French; code, commits, skills and registry in English.
- Change `CLAUDE.md`, skills or curated registry files only with the owner's approval, then commit here. Push only when asked.
- Never bypass a guard deny: explain and give the owner the exact command.
- Evaluate before adopting anything (maintenance, license, scope, telemetry); vendor pinned copies, never `main`.
- Windows: the symlink install needs Developer Mode; the PC runs Windows 11 26H2.

## Decisions
- 2026-10-06: unused plugin MCP servers (Slack, Linear, Asana, Atlassian, Notion, Intercom, S&P) denied by URL; Figma kept. Since 2026-10-15 written by install.sh on every machine (it had been PC-only).
- 2026-10-06: added Context7, Android CLI, Blender Lab (port 9877) and MCP for Blender (9876, telemetry off).
- 2026-10-07: OrcaSlicer and `printer3d` (Creality K1C rooted, Moonraker, klipper mode); Kiln rejected (account, Moonraker anyway).
- 2026-10-07: Windows install by real symlinks rather than copies; `install-windows.bat` delegates to `install.sh`.
- 2026-10-07: guard ported to Windows paths (Git Bash, system folders) and to PowerShell; hook output in UTF-8.
- 2026-10-07: Stripe through the claude.ai connector, test mode only (the local server's localhost OAuth redirect never completed).
- 2026-10-07: design plugin's gmail and google calendar duplicates denied by `serverName` (not present on the Mac on 2026-10-15; not re-added).
- 2026-10-07: routing rule renamed "raisonnement v3.5"; tag `raisonnement-v3.5` on `fa774bc`.
- 2026-10-07: Unity Editor + CLI MCP bridge and a game-dev domain (`ceba8a0`, another session).
- 2026-10-11: REA vendored (skill pinned `ed084b3`); agent `reverse-engineer` preloads only that skill and runs `rea-agents@6.4.0` as an inline MCP server, not a global one.
- 2026-10-11: project memory rule in `CLAUDE.md` (`docs/ai/MAP.md` + `STATE.md`); applied to this repo first.
- 2026-10-15: all picked skills global on every machine (owner), incl. anatomy, motionmaxxing, universal-modder, watch-skill.
- 2026-10-15: fal declined (paid): game/mod assets made by code or CC0 (CLAUDE.md Technology); guard asks before `um fal`.
- 2026-10-15 coherence pass (owner approved): CLAUDE.md "Precedence" block names superpowers (1% rule off,
  grilling replaces brainstorming/writing-plans gates), ponytail (code only; kept in full mode by the owner),
  agent MUST/PROACTIVELY wording, a test rule, French for skill-prescribed text, and owners for overlapping skills.
  Vendored descriptions narrowed and broken references fixed (list in vendor/README.md "Local patches").
  Guard denies `watch-skill setup` (rewrites every agent's MCP config). studio-design leads design;
  impeccable only on request; it stays global (owner, 2026-10-15).
- 2026-10-17: IA locale project ABANDONED (owner). Everything local-model was removed from the repo (`local-ai/`,
  `bin/ia-locale`, the `local-ai` domain, the `lm-studio` and `heretic` registry tools, the install.sh / install-windows.bat
  blocks, the vault's ia-locale catalogue and ChatGPT-MD local-agent note) and a deletion commit was pushed. Kept:
  raisonnement v5 and the Obsidian vault. On the PC, the owner uninstalls heretic (`~/.heretic`), CloudCLI
  (`npm uninstall -g @cloudcli-ai/cloudcli`), the LM Studio models and `~/.ia-locale` (commands handed over; the guard
  refuses out-of-project deletes). The studio is back to Claude-only reasoning.

## Done (verified)
- 2026-10-07: `test-guard` 173/173, `test-git-hooks` 10/10, `verify-windows.bat` 28 ok / 0 problems.
- 2026-10-11: `doctor` 63/63 skills (now expects 66 studio+vendored) and 25/25 agents loaded; `reverse-engineer` answered from a headless session with only `reverse-engineer-anything` preloaded and the `mcp__rea__*` tools.
- 2026-10-11: REA agent and project-memory rule committed and pushed.
- 2026-10-15 (macOS): `test-guard` 136/136 (173 on Windows, likely the Windows-only cases; unconfirmed), `test-git-hooks` 10/10, `build-index` 0.4 s / 6.8 KB.
- 2026-10-15: added skills across all machines (owner: "all skills on all machines"). Vendored
  (pinned, symlinked by install.sh): motionmaxxing, anatomy, convert-documents-to-markdown (anydoc,
  version-pinned + hosted-OCR disabled). Plugins (plugins.yaml, `--plugins`, installed this Mac):
  text-to-cad@earthtojake, universal-modder@universal-modder, watch-skill@watch-skill,
  i-have-adhd@i-have-adhd, andrej-karpathy-skills@karpathy-skills. All show ✓ in the index, none
  unmapped. On other machines: `git pull && ./install.sh && ./install.sh --plugins`.
  Caveats recorded in plugins.yaml: text-to-cad telemetry (DO_NOT_TRACK=1), modder needs a paid fal
  key for assets, watch-skill install only (never `setup --yes`), adhd/karpathy not always-on.
- 2026-10-15: plugin MCP servers fixed on this Mac: `brew install uv` (text-to-cad ✔ connected),
  `watch-skill[standard,whisper]==1.4.3` CLI via uv (✔ connected; base package lacks fastmcp).
  install.sh now writes `env` DO_NOT_TRACK=1 + MCP_TIMEOUT=60000 (watch-skill starts in ~38 s);
  `--plugins` installs the watch-skill CLI. Fusion still failing (app not running).
- 2026-10-15: fal declined by the owner (paid): install.sh writes `deniedMcpServers`
  `https://mcp.fal.ai/*`; `claude mcp list` no longer shows it. No ComfyUI for now.
- 2026-10-15: the 2026-10-06 MCP denials were missing on this Mac (likely PC-only); now in
  install.sh DENIED for every machine: Slack, Linear, Asana, Atlassian, Notion, Intercom, S&P
  (kfinance.kensho.com), by serverUrl. Desktop-plugin servers are invisible to the CLI: confirm
  after an app restart that they no longer show "requires authentication".
- 2026-10-15 coherence pass verified: `test-guard` 148/148, `test-git-hooks` 10/10, index with no unmapped
  skill, trigger evals 46/46 (44 first pass; 2 test defects fixed with the `borne-site` fixture), incl.
  collision cases: architecture diagram → diagram-design not anatomy, isometric figure → anatomy, small
  change → no grilling/brainstorming, new project → grilling not brainstorming, launch video → motionmaxxing.
- 2026-10-15 (owner, after 2 grilling rounds): "native" behavior = rules in CLAUDE.md, not plugins: ask first when
  the goal is ambiguous (≤4 questions with recommendations), caveman-lite French output led by result + next action.
  caveman 4.0 not installed (installer scans agents/logins, account-based routing). Obsidian vault
  `~/Obsidian/Studio` (private repo `farfadesk/obsidian-studio`): repo stays the source, post-commit hook copies
  docs/ai, reports go straight to the vault, no Obsidian MCP (zero per-session tokens). Obsidian Git plugin syncs.
  install-windows.bat now installs plugins from plugins.yaml (it had 5 hardcoded) plus uv and Obsidian.
- 2026-10-15: vault graph = `Studio.md` → `Projets/<repo>/<repo>.md` (all 11 own GitHub repos, tag #projet) → each note in the folder; generated by `bin/vault-index` (hook + install), graph colors in the vault's `.obsidian/graph.json`.
- 2026-10-15 routing pass: domains.yaml reorganized (new `documents`, `media`; desktop and built-in skills mapped);
  index puts studio skills first, flags unmapped plugins, and tells to load the fitting skill (none for questions or
  small edits). CLAUDE.md "Use without being asked" rule (debugging at investigation start, deep-research, humanizer,
  watch-skill, reverse-engineer agent). Evals track agents; 58/58 incl. 18 over-use traps.
- 2026-10-15: skills NOT moved to Obsidian (selection uses the native descriptions; reading a vault catalogue per task would cost tokens). Instead: generated catalogue `Catalogue/<domain>.md` for the owner (205 entries), and the index says to combine skills across domains.
- 2026-10-16 token pass outcome: karpathy/adhd stay uninstalled. Everything that cut tokens was REVERTED because
  skills stopped triggering: listing budget 0.006 (7 studio-* failures), shortened descriptions and the superpowers
  SessionStart neutralization (final salvo 45/58; restoring the hook fixed 6/12, the long descriptions 5 of the rest).
  Lesson: the skill listing (~5,300 tokens) and the superpowers injection (~850) are worth their cost.
- 2026-10-16: routing rule renamed "raisonnement v5" (tag `raisonnement-v5`). Final salvo: test-guard 148/148,
  test-git-hooks 15/15, doctor 0 problems, index clean, trigger evals 54/58 on the full pass; the 4 misses replayed
  3x: diagram-design and motionmaxxing added to the "Use without being asked" line → 3/3 (neighbours 3/3);
  ecom-stripe-checkout and motion-gsap-scroll flaky at 2/3 (accepted).
- 2026-10-15: RE "merge" settled as a studio-authored tool-routing note added to
  `agents/reverse-engineer.md` (jadx/apktool/Ghidra/Frida/Burp/pwntools/angr), analysis-first,
  within REA's scope. apk-reverse/reverse-skill content NOT copied (classifier blocks + their
  agent-directed text); patch/repack deliberately excluded. Both repos marked rejected in sources.yaml.
- 2026-10-15: CI workflow `.github/workflows/tests.yml` (branch `ci-and-fast-guard-tests`, not pushed, never run on
  GitHub yet). test-guard parallelized (thread pool + barriers) and test repos skip the global git hooks:
  27 s -> ~10 s on this Mac (>100 s not reproduced), still 148/148; test-git-hooks 15/15. Windows count is
  higher because of ~38 Windows-only cases (Git Bash paths, PowerShell), not a different suite.
- 2026-10-16: `tests/run-triggers` fixed for Windows (reads `claude` output as UTF-8; a process the runner kills
  exits 1 there, not -9, so that is no longer counted as an error) and got a `--timeout` option. Kept (general test infra).
- 2026-10-31 (macOS): updated to `963c04c` (was 16 behind), `install.sh` rerun. Fixed the post-commit vault hook:
  `_dispatch` still passed `ChatGPT_MD` to `git add`, which fails once vault-index stops writing it (no vault commit).
  test-guard 148/148, test-git-hooks 15/15 (14 before the fix). doctor: 3 problems, all from the headless `claude`
  session (OAuth expired: account skills and the guard probe unseen); rerun after `claude` login.

- 2026-12-02 PC, zip import to full install: re-cloned from GitHub (zip tree = bb86c48), img2threejs submodule back,
  install.sh rerun. Claude Code CLI 2.1.334 native in ~/.local/bin (added to the user PATH), the 8 plugins of
  plugins.yaml, watch-skill CLI 1.4.3 (uv). verify-windows.bat 32 ok / 0 warn / 0 fail from a terminal using the registry
  PATH; test-guard 185/185, test-git-hooks 15/15, index: every plugin ✓, no unmapped skill. Fixed: install.sh
  --plugins (Python prints CRLF on Windows, so the marketplace "-" got a trailing CR and set -e killed the loop;
  the official marketplace is now added for @claude-plugins-official ids, a fresh CLI didn't know it; failed adds or
  installs are reported and the loop and the uv step go on; checked offline with stub claude/uv);
  verify-windows.bat (no-upstream message, expected plugins read from plugins.yaml instead of 5 hardcoded, says
  when claude is installed but not on PATH).

## Next
- Windows lessons (2026-12-02): the Claude desktop app redirects AppData\Roaming for its own tools, so pip --user, uv
  or npm installs meant for the system must run in a real terminal; `install.ps1 stable` downloads a second binary when
  stable != latest (use the default); the native installer doesn't put ~/.local/bin on PATH.
- PC notes: text-to-cad 0.11.22 declares no MCP server (skills only) and skipped its npm packages (package.json
  overrides); universal-modder's fal MCP stays denied; ponytail userConfig at defaults (local ledger, no webhook).
  A 0-byte ~/.local/share/claude/versions/2.1.331 is left from a stalled install (harmless on channel latest; the guard
  refuses deleting it). Terminals opened from the Claude app see the new PATH after an app restart.
- Owner, Mac cleanup after the IA locale abandon: `~/.ia-locale` removed 2026-10-31; `~/.lmstudio` (models) if unwanted. The vault
  on this Mac still tracks `ChatGPT_MD/agents/Consignes studio.md` and has the chatgpt-md plugin staged; its remote
  doesn't show the removal yet.
- Owner, once per machine: open `~/Obsidian/Studio` in Obsidian and enable the Obsidian Git plugin (auto commit+sync).
- Owner: disable the sp-global plugin in the app (its MCP is denied, its
  skills cannot work); restart the app to confirm the denied servers are gone; push when ready.
- Owner, PC cleanup after the IA locale abandon (guard refuses out-of-project deletes, so run these yourself):
  `Remove-Item "$HOME\.heretic" -Recurse -Force`; `npm uninstall -g @cloudcli-ai/cloudcli`;
  `Remove-Item "$HOME\.ia-locale" -Recurse -Force`; `Remove-Item "$HOME\.lmstudio\models" -Recurse -Force`;
  `Remove-Item "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\IA locale.lnk"`. LM Studio and VS Code apps left (winget uninstall if wanted).
- Guard false positive: `Remove-Item env:VAR` (session env var) is blocked as a registry/provider removal.
- Guard false positive: `curl localhost... | python3 -c` (stdin is data, not code) is blocked as download-and-run.
- Owner: push `ci-and-fast-guard-tests` and check the first Actions run (Windows python3 shim and symlinks untested).
- Declared but missing tools: Unity, Blender, OrcaSlicer, K1C, STM32CubeIDE, OpenOCD, Figma auth, Context7;
  yt-dlp for watch-skill URLs. Fusion MCP answers only while Fusion runs.
- Unrelated claude.ai connectors (Revolut, hotels, jobs, Canva...) still load every session.

## Open
- Local `~/.claude/skills/skill-creator` (stray Jun 3 copy) moved to `~/.claude/backups/claude-studio-20261015-dedup/`; domains.yaml now names `anthropic-skills:skill-creator`.
- Guard limits: script contents (.ps1, python) are not analyzed; the desktop terminal is judged as both bash and PowerShell and may over-ask.
- No native reverse-engineering engine installed (Ghidra + JDK, JADX).
