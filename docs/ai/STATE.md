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
- 2026-10-06: unused plugin MCP servers (Slack, Linear, Asana, Atlassian, Notion, Intercom, S&P) denied by URL in `~/.claude/settings.json`; Figma kept.
- 2026-10-06: added Context7, Android CLI, Blender Lab (port 9877) and MCP for Blender (9876, telemetry off).
- 2026-10-07: OrcaSlicer and `printer3d` (Creality K1C rooted, Moonraker, klipper mode); Kiln rejected (account, Moonraker anyway).
- 2026-10-07: Windows install by real symlinks rather than copies; `install-windows.bat` delegates to `install.sh`.
- 2026-10-07: guard ported to Windows paths (Git Bash, system folders) and to PowerShell; hook output in UTF-8.
- 2026-10-07: Stripe through the claude.ai connector, test mode only (the local server's localhost OAuth redirect never completed).
- 2026-10-07: design plugin's gmail and google calendar duplicates denied by `serverName`.
- 2026-10-07: routing rule renamed "raisonnement v3.5"; tag `raisonnement-v3.5` on `fa774bc`.
- 2026-10-07: Unity Editor + CLI MCP bridge and a game-dev domain (`ceba8a0`, another session).
- 2026-10-11: REA vendored (skill pinned `ed084b3`); agent `reverse-engineer` preloads only that skill and runs `rea-agents@6.4.0` as an inline MCP server, not a global one.
- 2026-10-11: project memory rule in `CLAUDE.md` (`docs/ai/MAP.md` + `STATE.md`); applied to this repo first.

## Done (verified)
- 2026-10-07: `test-guard` 173/173, `test-git-hooks` 10/10, `verify-windows.bat` 28 ok / 0 problems.
- 2026-10-11: `doctor` 63/63 skills and 25/25 agents loaded; `reverse-engineer` answered from a headless session with only `reverse-engineer-anything` preloaded and the `mcp__rea__*` tools.

## Next
- Nothing pending. REA agent, project-memory rule and the Unity registry commit are on GitHub (`471492c`, 2026-10-11).

## Open
- `doctor`: `domains.yaml` names `graphify` and `skill-creator`, not installed on this PC.
- Guard limits: script contents (.ps1, python) are not analyzed; the desktop terminal is judged as both bash and PowerShell and may over-ask.
- No native reverse-engineering engine installed (Ghidra + JDK, JADX).
