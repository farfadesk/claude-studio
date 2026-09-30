---
name: studio-qa
description: >
  Verification and quality gate before any meaningful work is called finished: build, types, lint and tests; runtime and console errors; visual QA in a real browser at mobile, tablet and desktop sizes; accessibility, performance, SEO/metadata, loading/empty/error states, forms and links; secrets, security and RGPD basics; firmware builds and flash/RAM size for embedded projects; ending with an honest report of what was and wasn't verified. Use it after implementing or changing a feature, before saying something works or is ready, before a commit, PR, release, deploy or flash, and whenever the user asks to test, check, verify, audit or review, or asks whether something is ready or works ("vérifie", "teste", "ça marche ?", "c'est prêt ?", "prêt pour la prod ?", "avant de push", "avant la mise en prod", "avant de flasher", "corrige ce qui cloche"). Load it first, before inspecting the project: it defines what to inspect. Not for writing one unit test or explaining a concept.
metadata:
  domains: [qa]
---

# Studio QA

Verification exists because "it compiles" and "it looks right in the code" are not evidence. The output of this skill is **evidence**: what was checked, how, and the result, plus a clear list of what wasn't checked.

## 1. Scope the checks

Start from what changed and what could break. Pick the relevant checks from the matrix; running irrelevant ones wastes time and buries the signal.

| Project type | Usually relevant |
|---|---|
| Web front-end | build, types, lint, tests, console/network errors, visual QA at 3 sizes, a11y, performance, SEO/metadata, states, forms, links |
| Backend / API | build, types, tests, input validation, authz on every route touched, error handling and leakage, logs (no personal data or secrets), migrations |
| Embedded firmware | compile with the project's toolchain, warnings, flash/RAM size vs. the chip's limits, pin/peripheral config changes, behaviour on hardware (ask the user, since you can't observe the board) |
| Mobile (Android/Kotlin) | `./gradlew build` / tests / lint, layouts at small and large widths, dark mode if supported, permissions |
| CLI / scripts | run on real inputs and edge inputs, exit codes, error messages |

## 2. Run what the project already runs

Look for the project's own commands before inventing any: `package.json` scripts, `Makefile`, `justfile`, `.github/workflows/*` (run what CI runs), README, `./gradlew tasks`, `platformio.ini`, `arduino-cli` sketch config. Report the exact commands.

For embedded:
- STM32/Arm: build with the project's build system, then `arm-none-eabi-size <elf>`. Compare text+data (flash) and data+bss (RAM) with the MCU's capacity.
- Arduino: `arduino-cli compile --fqbn <board> <sketch>` prints program and dynamic memory usage.
- Treat new warnings as findings. Flashing and hardware tests need the user's go-ahead and their eyes on the board.

## 3. Runtime and visual QA for anything with a UI

Judge visual quality from rendered pages, not from source code.
1. Start the app (in the desktop app: `preview_start` with `.claude/launch.json`; otherwise the project's dev command in the background).
2. Open it with the available browser tooling (desktop Browser pane tools, Claude in Chrome when the user asks, or Playwright if the project has it).
3. Read console errors and failed network requests. Each one is a finding until explained.
4. Screenshot at **375×812 (mobile), 768×1024 (tablet), 1440×900 (desktop)**. Look for: overflow and horizontal scroll, broken wrapping (long French words, long buttons), overlapping elements, hierarchy, tap target sizes, image crops, font loading.
5. Exercise the critical flows by actually interacting: navigation, forms (valid and invalid input), cart/checkout, modals, keyboard only (Tab through: is focus visible and logical? can you escape modals?).
6. If there's motion: emulate reduced motion and check the reduced experience still makes sense.
7. Fix, re-screenshot, repeat until clean. Reset any viewport emulation when done.

If the browser pane can't produce screenshots (pane hidden), fall back to DOM inspection (computed styles, layout metrics, `scrollWidth > clientWidth` for overflow) and say which checks were done without visuals.

## 4. Accessibility

Prefer tooling the project already has (eslint-plugin-jsx-a11y, @axe-core/playwright, Lighthouse CI). If none exists, adding one as a dev dependency is a normal decision; mention it. Manual checks that tools miss: heading order, focus order and visibility, labels and error messages, alt text quality, contrast on real backgrounds, content not conveyed by color alone, `lang` attribute. For a full WCAG audit, chain `design:accessibility-review` if available.

## 5. Performance

- Web: Lighthouse (`npx lighthouse <url> --view` or the project's setup), LCP element and its weight, CLS sources, JS bundle size, image formats and sizes, font files. Test mobile throttling for public sites.
- 3D/WebGL: FPS on a mid-range target, draw calls, texture memory, time to first render, fallback when WebGL/WebGPU is unavailable.
- Budgets: if the project defines them, check against them; if not and it matters, propose some.

## 6. SEO and metadata (public web pages)

`<title>` and meta description per page, `lang`, canonical, Open Graph/Twitter cards, one `h1`, sitemap and robots, structured data where it helps (products, articles, local business), no accidental `noindex`, readable content without JS for key pages.

## 7. States and edge cases

Loading, empty, error, offline, slow network; zero / one / many items; very long text and French strings; invalid input and server errors; double submission; back button after an action.

## 8. Security and privacy pass

- Secrets: scan the diff (`git diff` + staged) for keys, tokens, `.env` content; check that `.env*` are git-ignored.
- Input validation and authorization on the server side for anything touched; no stack traces or internals in error responses.
- Third-party scripts and trackers: under RGPD, no non-essential cookies or trackers before consent, and refusing must be as easy as accepting. Forms collecting personal data need a stated purpose and minimal fields.
- For substantial changes, chain `security-review`. Legal conclusions go to the user (and a professional where it matters); a checklist is not compliance.

## 9. Quality gate

Before calling the work finished, answer honestly:
- **Product**: does it solve the problem that was asked?
- **UX**: will users understand what to do?
- **Design**: coherent identity? Could it pass for a generic template? (For UI, run the self-critique in studio-design.)
- **Code**: maintainable, consistent with the codebase?
- **Performance, accessibility, security, privacy, responsive**: covered at the level this change needs?
- **Production**: could it realistically ship? What's missing?

If an important answer is "no", keep working instead of reporting.

## 10. Report

Keep it short and factual, in French for the user:

```
Vérifié
- <check> — <how: command / tool / viewport> — <result>
Non vérifié
- <check> — <why: needs hardware, needs credentials, out of scope…>
Problèmes restants
- <issue> — <impact> — <proposed fix>
```

Never write "fini", "prêt pour la prod" or "conforme RGPD" without the evidence above. "Compile et tests OK, non testé sur la carte" is a good report; "tout marche" is not.

For an independent second look on substantial work, a subagent reviewer (or `code-review`) can verify in parallel; synthesize its findings rather than pasting them.
