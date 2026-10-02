---
name: studio-library
description: >
  The user's personal capability library and gap procedure: their GitHub stars, star lists and own repos (synced with license, activity and stale/archived flags), their curated visual references, the external tools installed on this Mac (Fusion, Arm toolchain, arduino-cli, Android Studio, Blender/Figma bridges) with how Claude can drive each one, and the checklist for evaluating any external library. Load it before recommending or comparing libraries, frameworks or tools, before any web search on the question, since it holds the user's prior art and the evaluation criteria. Also use it before building something that may already exist, and whenever a task needs a library, framework, tool or example chosen: starting a project or feature, comparing dependencies, looking for prior art or reusable code, "est-ce que j'ai déjà un repo…", "quelle lib / quel outil", "mes repos", "mes étoiles", "ma bibliothèque", "mes références", or any request to drive CAD (Fusion), PCB (KiCad), embedded (STM32, Arduino), Blender or Figma from Claude. Also use it when a needed capability seems missing. Not needed for routine edits inside a codebase whose stack is already chosen.
metadata:
  domains: [library]
---

# Studio library

Everything lives in `~/claude-studio/registry/`:

| File | What it holds | Who writes it |
|---|---|---|
| `github.json` | Starred repos, star lists, own repos, with language, license, last push, topics and flags (`archived`, `stale` = no push for 18 months, `no-license`, `license-unclear`) | `bin/sync-github` (generated, refreshed weekly by the session hook) |
| `references.yaml` | Visual/design references: what each one is a reference *for*, principles worth extracting, what not to copy | curated (propose changes to the user) |
| `tools.yaml` | External tools, how they're detected and how Claude can drive them (cli, mcp, none) | curated |
| `domains.yaml` | Domain → skills, agents, plugins, tools, GitHub lists, planned capabilities | curated |
| `plugins.yaml` | Claude Code plugins the studio expects, with license, hooks and caveats (`./install.sh --plugins`) | curated |
| `sources.yaml` | Catalogs to search during gap analysis (public-apis for free APIs, awesome-mcp-servers for MCP servers) and projects already evaluated and **not** installed, with the reason | curated |

Vendored third-party skills and agents (ECC selection, img2threejs) live in `~/claude-studio/vendor/`; its README gives upstream, license and pinned commit.

The session index already shows the live status of all this. Open these files for details.

## Look for prior work first

The question to ask before building is "does something I (or the user) already have solve part of this?"

```bash
R=~/claude-studio/registry/github.json
# own repos, most recently pushed first
jq -r '.repos | to_entries[] | select(.value.own) | "\(.value.pushed_at[:10])  \(.key)  [\(.value.language)]  \(.value.description)"' $R | sort -r
# search everything by keyword in name, description or topics
jq -r --arg q "stm32" '.repos | to_entries[] | select((.key+" "+.value.description+" "+(.value.topics|join(" "))) | ascii_downcase | contains($q)) | "\(.key)  \(.value.flags)"' $R
# repos of one star list
jq -r --arg l "3d" '.lists[] | select(.name|ascii_downcase==$l) | .repos[]' $R
```

The user's own repos are prior art too: an STM32 arcade cabinet, an escape-game nightlight, a Kotlin pantry app, a Wi-Fi scanner in C++, and others. Reusing their own patterns (pinouts, drivers, project structure) is often better than a new library.

Inspect a repo without cloning: `gh repo view OWNER/REPO`, `gh api repos/OWNER/REPO/readme --jq .content | base64 -d`, `gh api repos/OWNER/REPO/contents/PATH`. Clone shallowly into the scratchpad only when you need the architecture.

## Evaluate before reusing anything external

Stars are a popularity signal, not a quality one. Check, and report briefly:

- **Maintenance**: last push, recent releases, whether issues get answered. `archived` or `stale` flags are strong warnings.
- **License**: MIT/BSD/Apache allow reuse with attribution. GPL/AGPL obligations spread to the user's project. `no-license` means all rights reserved, so read it for ideas but don't copy code.
- **Dependencies and weight**: what it pulls in, bundle or firmware size impact.
- **Security**: known advisories (`gh api repos/OWNER/REPO/security-advisories`, `npm audit`, `pip-audit`), supply-chain red flags.
- **Compatibility**: versions, platforms, the project's existing stack.
- **Fit**: does it solve *this* problem, or would adapting it cost more than writing it?

Compare with one or two alternatives (official docs first, then maintained open source; GitHub search via `gh search repos`). Then say which reuse mode you recommend: add as a dependency, adapt the idea, or copy a snippet with attribution where the license allows.

## External tools

Read `tools.yaml` for how each tool can be driven:
- **cli**: run it directly (e.g. `arm-none-eabi-gcc` + `arm-none-eabi-size`, `arduino-cli compile`, `kicad-cli`, `./gradlew`).
- **mcp**: use the MCP tools with that server prefix. Check the deferred tool list; a server can be declared but not connected (Blender needs the app running, Figma needs authorization via `/mcp`).
- **none**: GUI-only for now. Options, in order: an official or well-maintained MCP server or bridge, a local script/add-in using the app's API (Fusion has a Python API), or computer-use for one-off actions. Propose; don't install.

## Gap analysis

When the task needs a capability nothing covers:

1. Name the missing capability precisely and why the task needs it.
2. Search, most trusted first: plugin marketplace and skill search tools if available (`SearchPlugins`, `SearchSkills`), the MCP registry search, official docs and repos of the tool vendor, then GitHub and the web.
3. Compare two or three options: what each gives, maintenance, license, security (what access it gets: files, network, accounts), install effort.
4. Recommend one, with installation steps and risks, and **wait for the user's approval** before installing or connecting anything consequential.
5. Never simulate the capability ("I'll pretend Fusion did X"). Say what you can't do.

## Growing the library

- **A repo worth remembering**: star it on GitHub and add it to a star list named after a domain in `domains.yaml` (`github_lists`: e.g. `3d`, `ecommerce`, `stm32`). Then run `~/claude-studio/bin/sync-github`; the session hook also refreshes the file weekly.
- **A new visual reference**: analyze it (studio-design explains how), then propose the `references.yaml` entry to the user.
- **A new tool or bridge**: propose a `tools.yaml` entry with `detect` rules and map it in `domains.yaml`. The next session index picks it up automatically.
