---
name: studio-3d
description: >
  Real-time 3D and games on the web: Three.js (WebGL and WebGPU/TSL), React Three Fiber and drei, Babylon.js, PlayCanvas; product configurators, interactive 3D scenes on a site, scroll-driven 3D, small web games and playful 3D portfolios; the asset pipeline from Blender or CAD to optimized glTF (gltf-transform, Meshopt/Draco, KTX2); rendering budgets, loading, mobile performance, fallbacks and accessibility of 3D. Use it whenever a task involves building, fixing or speeding up anything rendered in 3D in the browser, choosing a 3D engine, preparing 3D models for the web, or a web game ("configurateur 3D", "scène 3D", "Three.js", "R3F", "WebGPU", "jeu web", "ça rame", "modèle glTF"). Pairs with studio-design for art direction. Not for CAD modeling of physical parts (studio-hardware) or 2D-only UI animation.
metadata:
  domains: [3d-web]
---

# Studio 3D

3D on the web is worth it when it shows something words and photos can't: a product from every angle, a configuration, a space, a playful experience. It fails when it's slow, heavy on mobile, or hides the content. Decide that the experience earns its cost before building it, then build it on a budget.

Versions below were checked on 2026-10-01; confirm against the project's `package.json` and current release notes before relying on them.

## 1. Choose the engine

| Need | Pick | Notes |
|---|---|---|
| A 3D scene inside a React/Next site, configurator, scroll-linked 3D | **React Three Fiber** (stable 9.x, React 19) + **drei** (10.x) on **three.js** | R3F v10 / drei 11 are alpha (WebGPU-first): don't start production work on them without a reason |
| Same, without React, or maximum control | **three.js** directly (r186 at check time) | Largest ecosystem and examples |
| Full engine with editor, inspector, physics, mature WebGPU, TypeScript-first | **Babylon.js** 9.x | Good for complex apps and games |
| Team or editor-centred workflow, lightweight runtime | **PlayCanvas** 2.x (`@playcanvas/react`, web components) | Hosted editor |
| A small 2D game | not this skill's 3D stack: consider a 2D engine (Phaser, PixiJS) or plain canvas | |

**WebGPU in three.js**: `WebGPURenderer` (import from `three/webgpu`) still has "experimental" status in the official manual, with automatic fallback to a WebGL 2 backend. Shaders are written in TSL (`three/tsl`), so `ShaderMaterial`, `onBeforeCompile` and the classic `EffectComposer` must be ported. For a production site today, `WebGLRenderer` remains the safe default; choose WebGPU deliberately (compute, large particle counts, TSL), and test the WebGL 2 fallback with `forceWebGL`.

## 2. Asset pipeline

Blender (or CAD → STEP → Blender) → glTF/GLB → **glTF-Transform** (4.x) → loaded with the matching decoders.
- `gltf-transform optimize in.glb out.glb` defaults to Meshopt compression, automatic texture compression and 2048 px max textures. Tune `--texture-size` down for mobile (1024 is often enough).
- Geometry: **Meshopt** (also compresses animation) or **Draco** (geometry only). Textures: **KTX2** (`etc1s` for color, `uastc` for normal maps) saves GPU memory and needs KTX-Software (`toktx`) installed; WebP/AVIF only reduce download size.
- In three.js, register `MeshoptDecoder`, `DRACOLoader` and `KTX2Loader` (drei's `useGLTF` handles Draco/Meshopt; KTX2 needs the loader set up with a renderer).
- Keep a budget per scene and check it: for a phone-friendly product scene, aim around a few hundred thousand triangles, under ~100 draw calls, a few MB of GLB, and textures that fit in mobile GPU memory. Merge meshes and use instancing for repeats; bake lighting/AO into textures when the scene is static.
- Blender can be driven by Claude through the official Blender Lab MCP (installed in Claude Desktop) once Blender 5.1+ is installed; its scripts run unguarded inside Blender, and the studio guard inspects them.

## 3. Performance rules

- **Render on demand** when nothing moves (`frameloop="demand"` in R3F; render on change in three.js) and pause when the canvas is off-screen or the tab is hidden.
- Cap device pixel ratio (`dpr={[1, 2]}`), consider adaptive resolution under load (drei `PerformanceMonitor`, `AdaptiveDpr`).
- Avoid per-frame allocations and React state updates in `useFrame`; mutate refs.
- Shadows and post-processing are the usual frame killers on mobile: bake, fake (contact shadows), or disable on low-end devices.
- Measure, don't guess: `renderer.info` (draw calls, triangles, textures), r3f-perf or stats.js, Chrome Performance panel, and a real mid-range phone. Report FPS and load time before and after a change.

## 4. Loading and progressive enhancement

- The page's content and primary action must work before (and without) the 3D: server-rendered text, a poster image of the scene, then the canvas loads lazily (dynamic import, `Suspense`) after the main content.
- Show real progress for heavy assets; preload only what the first view needs.
- Detect capability (WebGL 2 / WebGPU availability, `prefers-reduced-motion`, low memory) and fall back to images or a simpler scene. Never leave a blank canvas on failure.

## 5. Interaction and accessibility

- Controls must be obvious and forgiving: orbit limits, sensible zoom bounds, reset view, touch gestures that don't hijack page scroll (or a clear "interact" mode).
- Everything a configurator changes must also be reachable with normal, labeled HTML controls (buttons, selects), keyboard-accessible, announced to screen readers. The 3D view reflects the state; it is not the only way to set it.
- Respect `prefers-reduced-motion`: no auto-rotation or camera fly-throughs, or a calm alternative.
- Games and playful experiences: an escape hatch to plain content (see the Bruno Simon reference: "Unstuck"), pause, and audio off by default.

## 6. Configurators (commerce)

Model the configuration as plain data (options, constraints, price deltas) shared by the 3D view, the HTML controls, the URL (shareable configuration) and the cart. Validate the final configuration and price on the server. Generate a still image of the chosen configuration for the cart and the confirmation email. See studio-ecommerce for the checkout.

## 7. Verify

Before calling it done: FPS and load time on desktop and a mid-range phone, behavior with WebGL unavailable (fallback shown), reduced motion, keyboard path through the controls, memory stable after several minutes (no leaks: dispose geometries, materials, textures and render targets on unmount). Then studio-qa.
