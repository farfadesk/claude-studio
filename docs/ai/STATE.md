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
- 2026-10-16 IA locale (owner, 2 grilling rounds): heavy private code on a local model, LM Studio, separate app,
  same skills/hooks. Chosen: isolated VS Code "IA locale" + Claude Code extension pointed at LM Studio (only option
  with CLAUDE.md + skills + hooks/guard and a separate app; Claude desktop 3P mode would take over the whole app,
  OpenCode has no hooks). Model served by the PC (12 GB GPU) through LM Link; benchmark gpt-oss-20b / Devstral Small 2
  / Gemma 4 on the PC before fixing the model (placeholder `openai/gpt-oss-20b` in local-ai/settings.json).
  Obsidian chat: plugin ChatGPT MD (MIT, LM Studio native), agent note generated from CLAUDE.md. AirLLM rejected (too slow).
  Smoke test on the Mac (qwen3-4b): local session loads 154 skills, the index hook and plugin MCP servers; claude.ai
  connectors must be off (ENABLE_CLAUDEAI_MCP_SERVERS=false, else ~128 tool schemas overflow even 64k context);
  `--parallel 1` needed; the M1 8 GB ran out of GPU memory after 21 min: the Mac cannot host the model.
  Guard firing on a local-model tool call not verified (no tool call happened).
- 2026-10-16: IA locale has its own skills (owner): `local-ai/plugin/skills/<name>/SKILL.md`, loaded only by the app
  through CLAUDE_CODE_PLUGIN_DIRS (documented, Claude Code >= 2.1.280); verified a probe skill loads with the variable
  and is absent from a normal session. Listed in the vault as Catalogue/ia-locale.md. macOS app launches via
  `open -na 'Visual Studio Code' --args ...` (the shell-script version did not start).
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
- 2026-10-16 IA locale benchmark on the PC (RTX 4070 Ti 12 GB, 31 GB RAM; LM Studio logged in as farfadeskk, LM Link
  sees the Mac and the PC). Model kept: `openai/gpt-oss-20b` (already in local-ai/settings.json), loaded with
  `lms load openai/gpt-oss-20b -c 65536 --parallel 1 -y`. gpt-oss: coding task (2 bugs + run test) passed in 6 min;
  guard denied `watch-skill setup --yes` from a local-model tool call (verified); trigger subset 5/12: all 5 negatives
  pass, 0/7 positives (it never calls Skill), 1 LM Studio "peg-native format" 500. So IA locale gets rules + guard,
  not skill routing. Devstral Small 2 (2512) unusable as is: its LM Studio Jinja template raises "Only user, assistant
  and tool roles are supported, got system" on every Claude Code request (0/12, coding and guard never ran).
  `tests/run-triggers` fixed for Windows (UTF-8 decoding; a process we kill exits 1 there, not -9) and got `--timeout`.

- 2026-10-16 IA locale skill router (owner: "je veux que les skill fonctionne"; picked hook + better model, embeddings).
  `local-ai/plugin/hooks/route-skill.py`, UserPromptSubmit, IA locale only: nomic-embed-text-v2-moe (multilingual,
  512 MB, LM Studio) shortlists 5 skills from description sentences + quoted triggers, plus the skills CLAUDE.md's
  routing lines name; the loaded chat model picks one or none (JSON schema enum); SKILL.md injected (20k chars max).
  `--eval` on triggers.json (58 cases; 5 expect skills absent on this PC): embeddings alone 27 -> 36 (chunked);
  + gpt-oss chooser 40; + CLAUDE.md rules 44/58 at ~4 s/prompt (medium reasoning 46/58 but 10 s and empty answers).
  Verified in a real `claude -p` session with the IA locale env: plugin loaded, hook fired, studio-design injected,
  answer followed its brief step (partly). Better model: Qwen3-Coder-30B-A3B rejected: 18.6 GB spills past 12 GB VRAM,
  prompt processing ~100 tok/s, i.e. ~5 min before the first token of a 30k-token Claude Code turn.

- 2026-10-16 router v2 (owner: both improvements, several skills at once, delete unused models). Picks 0-3 skills per
  prompt (JSON array), injected together; CLAUDE.md-named skills always candidates; method skill pulls its domain skill.
  `local-ai/router-cases.json`: 47 cases (38 skills triggers.json never tests, 4 multi-skill `expect_all`, 5 negatives).
  `--eval`: 95/105 (3 misses are skills absent on the PC: watch-skill, modder, dataviz); 4/4 multi-skill. ~4-15 s per
  prompt. impeccable excluded from routing (CLAUDE.md: only on request). Deleted on the PC (owner): Devstral, Qwen3-Coder,
  nomic v1.5, and Ollama with its 6 models (49 GB); empty folder `%LOCALAPPDATA%/Programs/Ollama` left (guard denies).

- 2026-10-16 IA locale reverse engineering, tested on a packaged JS widget (zip): the router injects
  reverse-engineer-anything every time, and now tells the model to delegate to the `reverse-engineer` agent (skills
  preloaded by an agent are mapped from agents/*.md) and to look in the working directory first. gpt-oss-20b in 3 runs:
  never delegated (so REA's MCP tools were never used), analyzed the file once (unzip + read) then LM Studio failed
  ("peg-native format" 500, runtime llama.cpp cuda12 2.59.0 already latest), asked where the file was twice.
  Verdict: RE is unreliable in IA locale; use normal Claude Code (reverse-engineer agent) for it.
  LM Studio JIT reloads gpt-oss at 8192 ctx / parallel 4 after an unload -> 400 on a 32k Claude Code turn. Fix is
  the per-model default in the app (My Models > gear > Context Length 65536, parallel 1); its file format is undocumented.

- 2026-10-16 IA locale app (owner: not VS Code, an app like Claude Desktop; picked CloudCLI over VS Code-as-app and
  opcode, whose last release is 2025-08). CloudCLI 1.37.4 (AGPL, siteboon/claudecodeui, release 2026-10-09): Agent SDK
  with settingSources user/project/local + claude_code preset, so CLAUDE.md, skills, hooks, router and guard load;
  env from settings.json -> LM Studio, no Anthropic tokens. Checked: no telemetry SDK (outbound: GitHub release check,
  react-scan version ping, Google Fonts); default HOST 0.0.0.0 -> forced 127.0.0.1; tools disabled by default in its UI.
  Upstream allows one WORKSPACES_ROOT and a drive root never matches: local patch (patch-cloudcli.mjs) for several
  roots, verified C:\..., C:\Projets, M:\..., C:\Windows still refused. Launcher also fixes the 8k JIT load (lms load).
  PC drives are C: and M: (no D:). Its session list shows normal Claude sessions too (shared ~/.claude).

- 2026-10-16 IA locale model picker (owner: only Local and Claude; picked "Local + the Claude models"). Patches 3-5 in
  patch-cloudcli.mjs: "Local (<model>)" first and default; a Local turn gets IA_LOCALE_LOCAL_ENV (settings.json env:
  LM Studio, router plugin, connectors off) through the SDK `env` option, every other model runs on the user's Claude
  account (spends Claude tokens); Cursor/Codex/OpenCode removed from the UI. The server itself no longer carries the
  LM Studio env. Verified in-process: catalog order/default, bundle has no other provider. Not yet verified: a real
  Local turn and a real Claude turn from the window.

- 2026-10-16 heretic (owner: "je veux tout ce qu'il y a dans heretic", reversing the 2026-10-15 rejection). Installed
  heretic-llm[research]==1.4.0 (latest release; main is 2.0.0.dev) in ~/.heretic/venv, Python 3.12, torch 2.11.0+cu128
  (verified: cuda True on the RTX 4070 Ti, `heretic --help` runs). Registry: tools.yaml `heretic`, domain local-ai;
  removed from sources.yaml (that list is for rejected projects). IA locale model: the published
  bartowski/p-e-w_gpt-oss-20b-heretic-GGUF MXFP4_MOE (11.28 GB, Apache-2.0, same format as gpt-oss-20b);
  `lms get <hf-url>@<variant>` did not find the variant, so curl into ~/.lmstudio/models/bartowski/.
  Not verified: running heretic on gpt-oss-20b itself in 12 GB (bnb_4bit). Refused to help use it on the OFME
  (Online-Fix) Ready or Not copy.

- 2026-10-16 IA locale model switched to p-e-w_gpt-oss-20b-heretic (bartowski MXFP4_MOE GGUF, SHA-256 verified against
  the HF LFS oid). Same harness tests as gpt-oss-20b: coding task passed in 205 s (gpt-oss: 386 s), guard denied
  `watch-skill setup --yes`, router 8/8 on a mixed subset (incl. grilling on a project start, missed before).
  local-ai/settings.json: all 4 model vars. The original openai/gpt-oss-20b (12 GB) is unused; the guard refuses to
  delete ~/.lmstudio/models/lmstudio-community/gpt-oss-20b-GGUF, owner to run it.
  Full router eval with it: 96/105 after raising the chooser max_tokens 600 -> 1500 (its reasoning emptied 5 answers);
  misses: 3 absent skills, brag-slim for a launch video, 5 'no skill' on library/qa/adr/docker prompts. It adds
  grilling more often (portfolio, Python refactor).

- 2026-10-17 IA locale autonomy (owner: "il me demande de le faire, je veux qu'il fasse tout de lui-meme"). In the
  owner's session the heretic model answered `/reverse-engineer-anything` with commands for the user to run: the hook
  skipped slash prompts entirely. route-skill.py now adds an autonomy directive to every Local turn (use your tools,
  never tell the user to run what you can run, ask only for real decisions), slash commands included, plus agent
  delegation for agent-owned skills. Tested on the neutral gm-widget zip, slash form and plain form: both ran the
  tools themselves (unzip, Read) and answered right. Seen: the model prefixed Bash with
  `GATEGUARD_BASH_ROUTINE_DISABLED=1;` (copied from the ecc GateGuard message; an inline shell var does not reach
  the hook, studio-guard unaffected). Not tested on the OFME copy, by choice.

- 2026-10-17 IA locale skill `game-asset-extraction` (local-ai/plugin/skills): the Phasmophobia method (inventory, engine
  detection, Unity via UnityPy 1.25.4 / AssetRipper 2.0.0, Unreal via repak 0.2.3 + retoc 0.1.5, UE4 meshes via UE
  Viewer, UE5 needs FModel GUI; Desktop/<Game>-cartographie; no launch, stop on AES or anti-cheat). Router picks it
  (2 new cases pass). Autonomy directive now says Glob/Get-ChildItem, not Grep, to find files. End-to-end on
  Phasmophobia (owner's Steam copy) FAILED: the heretic 20B still used Grep 5/6 times, recommended the archived
  AssetStudio and handed the user commands; nothing extracted. A 20B model does not chain this workflow even with the
  skill injected: it would need a single deterministic command (owner to decide). Test session moved out of the
  owner's Phasmophobia project.

## Next
- Owner: send a first message in the IA locale window, then check it reached LM Studio (server log). Mac launcher still opens VS Code.
- On the Mac: open "IA locale" and check it reaches the PC model through LM Link (PC: LM Studio open, model loaded).
- IA locale router: on the Mac, `lms get https://huggingface.co/nomic-ai/nomic-embed-text-v2-moe-GGUF -y` (or check LM Link serves the PC's), then run `route-skill.py --eval`. Remaining misses: motionmaxxing vs brag-slim, diagram-design, humanizer, ADR, search-first (flaky). Mac: remove unused qwen3-4b and nomic v1.5 in LM Studio.
- Owner, once per machine: open `~/Obsidian/Studio` in Obsidian and enable the Obsidian Git plugin (auto commit+sync).
- Owner: disable the sp-global plugin in the app (its MCP is denied, its
  skills cannot work); restart the app to confirm the denied servers are gone; push when ready.
- Install ChatGPT MD in Obsidian.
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
