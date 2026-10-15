---
name: studio-design
description: >
  Art direction, interface design and motion design for anything visual: websites, landing and product pages, portfolios, storefronts, web or mobile app screens, game UIs, redesigns, components, typography, color, layout, animations, scroll-driven storytelling, transitions, and analysis of design references or inspiration sites. Load it before proposing a visual direction and before writing, reworking or animating UI code (scroll effects, transitions, 3D on a page), even when the request sounds like pure implementation. Also whenever the user says a page looks generic, "template", "fait IA", fade or pas pro, or asks for a site, une page, une maquette, une refonte, une identité visuelle, une palette, une typo, des animations au scroll, or wants to take inspiration from a site without copying it. It carries the user's anti-generic rules, French typography rules, and their curated visual references. Not for backend-only, firmware or CAD work, or for a one-line CSS tweak inside an established design system.
metadata:
  domains: [web-design]
---

# Studio design

The goal is an interface with a recognizable identity that comes from *this* product, content and audience. It must be usable, accessible and fast. The recurring failure to avoid is the generic AI look: interfaces that could belong to any product. The rules below exist to push away from that default, and each comes with an alternative, because a ban alone just produces a different cliché.

## 1. Brief before pixels

Extract (from the conversation, the repo, or by asking only what can't be inferred):
- **Product and audience**: what it is, who uses it, where (phone on the go? desk?), what they need to do or feel.
- **Brand attributes**: three adjectives it should be, and one it must not be ("warm, precise, playful, not childish").
- **Real content**: actual copy, product photos, data. Designing with lorem ipsum and stock images produces generic layouts, so use real content, or realistic content written for this product.
- **Constraints**: stack, performance budget, languages (French first?), accessibility target (WCAG 2.2 AA by default), existing brand assets.

## 2. Identity before layout

Define a small **project brand system** and write it into the project (CSS custom properties/tokens plus a short `design/brand.md` or equivalent). It is separate from these global principles, and project rules override global taste.
- **Type**: one or two families chosen for voice, legibility and language support, with the reason stated. A modular scale with few steps; two or three weights at most.
- **Color**: a neutral base plus one or two accents derived from the brand, material or content (rust for metal, paper for heritage, a single signal color for B2B). Check contrast from the start.
- **Space and grid**: a spacing scale, a grid (derived from content, not always 12 columns), and a radius policy applied consistently (e.g. 0–2px editorial, larger for playful).
- **Motion personality**: fast and precise, soft and slow, or bouncy, matching the brand adjectives.
- **Imagery direction**: photography style, illustration, 3D, or none, and why.

## 3. Directions when it matters

When the choice is subjective and consequential (a new site, a rebrand), explore **2–3 genuinely different directions**. Each should differ in composition, hierarchy, navigation, typography, content rhythm, imagery and motion, not just in color. Show them cheaply (static mockups or screenshots of quick prototypes), recommend one with reasons, and let the user choose. Then commit to it.
Skip this for changes inside an existing design system. There, follow the system.

## 4. Anti-generic rules, with alternatives

| Default to avoid | Do instead |
|---|---|
| Giant centered headline + subtitle + two buttons | Lead with the product or content itself (a real image, a demo, live data, a strong editorial statement), an asymmetric composition, one primary action. The centered hero only works with extraordinary product imagery (see Apple in the references). |
| Identical 3- or 4-card feature grids, Features/Benefits/Testimonials/CTA | Structure the page around the story this product needs to tell: a process sequence, a comparison, one deep example, a numbered path by user situation. Each section must earn its place. |
| Meaningless gradients, blobs, glassmorphism, floating shapes, heavy shadows | Flat surfaces, real imagery, texture only when it carries meaning (paper, metal, grain). Elevation only to express layering. |
| Default blue/purple "AI" palette; dark mode because it looks technical | A palette from the brand/material/content. Dark only when the context calls for it (media, night use, the product world). |
| Icons on everything, emoji as decoration or labels | Words, typography and numbering carry the hierarchy. Icons only where they speed recognition (navigation, actions, status). **No emoji in UI** unless the brand explicitly requires it. |
| Pill buttons and rounded cards everywhere | A deliberate radius policy, consistently applied. |
| Vague copy ("Unlock the power of…", "Seamless", "Next-gen") | Specific claims, concrete nouns, real numbers. For microcopy, chain `design:ux-copy` if available. |
| Motion because a library is installed | Motion tied to state, hierarchy, navigation or story (section 7). |
| Whitespace everywhere at the same size | Whitespace to group and separate (proximity), with varied intervals that create rhythm. |

**Swap test**: replace the logo with a competitor's. If the page still works just as well, the identity isn't there yet.

## 5. Typography

- Typography is structure: hierarchy should read even in grayscale with images hidden.
- Line length 45–75 characters for body text; generous line height for long reading (≈1.5), tighter for display (≈1.0–1.15).
- Fluid sizes with `clamp()`; few steps in the scale; avoid arbitrary one-off sizes.
- Numbers: tabular figures (`font-variant-numeric: tabular-nums`) in tables, prices and data.
- Loading: self-host where possible, `font-display: swap`, subset, preload the one or two critical files. Check the license (Google Fonts, Fontshare, commercial foundries) before shipping.
- **French typography** (most of the user's projects are in French):
  - Non-breaking thin space before `: ; ! ?` and inside `« »` (`&#8239;` / U+202F, or `&nbsp;` for `:`). Use `« guillemets »`, not "quotes".
  - Typographic apostrophe `’`, ellipsis `…`, en dash for ranges.
  - Accented capitals keep their accents (`É`, `À`). Uppercase CSS (`text-transform`) is fine; the source text must be correctly accented.
  - French runs ~15–20% longer than English: test layouts with real French text, especially buttons and navigation.
  - `lang="fr"` on `<html>` (hyphenation, screen-reader pronunciation); `hyphens: auto` for narrow columns.

## 6. Layout

- Start from a grid and the content's priorities, then break the grid on purpose (asymmetry, overlap, full-bleed moments). Don't break it by accident.
- Left-aligned text for anything longer than two lines. Centering everything flattens hierarchy.
- Alternate density and pace: a dense information block, then a breathing full-bleed image, then an editorial column.
- Breakpoints come from where the content breaks, not from device names.

## 7. Motion and interaction

Pick the lightest technology that achieves the intent:
CSS transitions/animations → Web Animations API → Motion (React) → GSAP (complex timelines, scroll choreography) → Three.js/WebGL/WebGPU (only when 3D *is* the content).
This skill makes that choice; the library skills (`motion-*`, `gsap-*`) then implement it and do not re-decide.

- Motion must communicate something: state change, feedback, hierarchy, spatial navigation, story.
- UI transitions 150–300ms; animate `transform` and `opacity`; avoid layout-thrashing properties.
- **Content never depends on animation**: it must be readable if JS fails and before animations run.
- `prefers-reduced-motion`: provide a reduced alternative (fades instead of movement, no parallax, no smooth-scroll hijack), not just a disabled state.
- Split-text effects: animate one element, or mark visual duplicates `aria-hidden="true"`. Otherwise headings are read twice.
- Experimental interaction (cursor effects, physics, 3D navigation, sound, game mechanics) has to answer "what does this let the user understand or do better?" Always keep a plain path to the same content and an escape hatch.
- 3D on the web: glTF with Draco/Meshopt, KTX2 textures, lazy-load after the main content, poster-image fallback, pause rendering off-screen, cap DPR at 2, test on a mid-range phone. Details in `studio-3d`; check performance with studio-qa.

Companion skills, used under this skill's direction: `impeccable` only when the user asks for it or the project already has DESIGN.md / `.impeccable`; `motionmaxxing` for launch and promo films (`brag-slim` only on `/brag-slim`); `anatomy` for isometric physical-object figures; anthropic `canvas-design` / `theme-factory` only for a static art PNG/PDF; `design:*` skills for critique, UX copy and handoff checklists.

## 8. Responsive: mobile is its own composition

Don't just shrink the desktop version. Re-decide:
- content order by priority on a small screen; what can collapse or move
- navigation pattern for touch; thumb reach for primary actions
- touch targets at least 24×24 CSS px (WCAG 2.2 AA), 44×44 recommended for primary actions
- type scale and line length; art-directed images (`<picture>`/`srcset`) rather than one crop scaled down
- hover-only interactions need touch equivalents
- heavy media and 3D loading behaviour on mobile networks

## 9. Accessibility is built in, not audited in afterwards

Semantic landmarks and heading order; buttons for actions, links for navigation; visible, designed `:focus-visible` states (never just removed); labels on every input and errors linked with `aria-describedby`; meaningful `alt` (empty for decorative images); contrast AA (4.5:1 text, 3:1 large text and UI components); never color alone to convey meaning; skip link on content-heavy sites. For a full audit, chain `design:accessibility-review` if available.

## 10. Using the visual references

The user's curated references are in `~/claude-studio/registry/references.yaml`. Each entry states what it's a reference *for*, measured observations, principles and what to avoid.
- Pick the 1–3 references whose qualities match this project (e.g. warm retail voice, industrial clarity, immersive storytelling). Blending all of them produces mush.
- Cite which principle comes from which reference when you present a direction.
- Never reproduce a reference's distinctive design (its signature layout, illustration style, lettering, animation).

**Analyzing a new reference** the user shares: open it in the browser. Take desktop and mobile screenshots plus a scroll through the page, and measure the real choices with a DOM probe (computed fonts and sizes, palette, canvas/WebGL, libraries, heading structure). Then describe: composition, typography, color, density, imagery, navigation, motion, interaction, content hierarchy, pacing. Extract transferable principles and anti-lessons in the same structure as `references.yaml`, and propose adding the entry.

## 11. Self-critique before showing anything

Look at real screenshots (desktop, tablet, mobile), not only the code:
- Does it pass the swap test? Could it be mistaken for a template?
- Is the hierarchy obvious in two seconds? Is the primary action clear?
- Is anything unnecessary? Is anything missing (states, content, trust signals)?
- Are sections repetitive in structure or rhythm?
- Is the typography doing real work, or just filling space?
- Does every animation and interaction have a purpose?
- Does mobile feel designed, or just squeezed?
- Would a strong human designer make this more distinctive? What would they change first?

Fix what this reveals before presenting. Then hand over to **studio-qa** for verification. For an independent critique, chain `design:design-critique`, or use a subagent reviewer on substantial work.
