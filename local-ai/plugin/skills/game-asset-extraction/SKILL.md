---
name: game-asset-extraction
description: Map an installed PC game and extract its assets (3D models, textures, maps, sounds, class and data names) into a folder on the Desktop, by static analysis of the game files, without launching the game. Use when the user asks to "reverse" a game, to get its assets, maps or 3D objects, to make a mod, or to study how a game is built ("reverse ce jeu", "récupère les assets", "les objets 3D", "les maps", "pour faire un mod", "cartographie du jeu"). Works from the game folder alone; never asks for the exe.
---

# Game asset extraction (IA locale)

The method that worked on Phasmophobia (Unity IL2CPP, Steam): look at the files, recognise the
engine, use the right extractor, write everything to a new Desktop folder. The game is never
launched, injected or modified.

## Scope
- Games the user owns (Steam, Epic, GOG...) for personal modding or inspiration. Never republish
  the extracted files: they belong to the studio that made the game.
- Read-only on the game folder. Output goes only to the new Desktop folder.
- Stop and say so if the archives are encrypted (Unreal AES key needed) or protected by
  anti-cheat files: do not try to crack keys or bypass protections.

## 1. Output folder first
`$HOME\Desktop\<Game>-cartographie\` with:
- `CARTOGRAPHIE.md`: what you found (engine and version, stack and plugins, systems, content
  inventory, what is unknown, the method used)
- `annexes\`: every script you write (so the user can rerun them)
- one folder per asset family: `modeles-3d\`, `textures\`, `maps\`, `sons\`, `donnees\`

## 2. Inventory the game folder (no questions)
The path the user gives is the game folder. List it yourself:
`Get-ChildItem -LiteralPath "<path>" -Force` then the subfolders, with sizes.
Find files by name with Glob or Get-ChildItem. Never use Grep to find files: Grep searches inside
file contents and returns nothing for binary files.

## 3. Recognise the engine from the files
| Files present | Engine | Go to |
|---|---|---|
| `<Name>_Data\`, `UnityPlayer.dll` | Unity | 4a |
| + `GameAssembly.dll`, `<Name>_Data\il2cpp_data\Metadata\global-metadata.dat` | Unity IL2CPP | 4a + names from metadata |
| + `<Name>_Data\Managed\*.dll` | Unity Mono | 4a + decompile DLLs (ilspycmd) |
| `<Name>\Content\Paks\*.pak`, `*.utoc`, `*.ucas`, `Engine\` | Unreal Engine | 4b |
| `*.pck` next to the exe | Godot | 4c |
Read the engine version too (Unity: first bytes of `globalgamemanagers` or `level0`;
Unreal: `Engine\Build\Build.version` if present, else the exe's file version).

## 4a. Unity
- Python venv in the output folder's `annexes\venv`: `python -m venv venv`, then
  `venv\Scripts\pip install UnityPy==1.25.4`.
- Load `<Name>_Data\level*`, `sharedassets*.assets` (+ `.resS`), `resources.assets` with
  `UnityPy.load(...)`. List object types first (`collections.Counter(o.type.name for o in env.objects)`).
- Meshes: `o.read().export()` gives OBJ text; write one `.obj` per mesh (skip names with LOD1+,
  collider, collision, helper). Textures: `o.read().image.save(png)`. Audio: `AudioClip.samples`.
- Scenes (`levelN`): walk GameObject → Transform → MeshFilter to rebuild a map with its
  transforms, one OBJ per room or the whole map.
- IL2CPP class and field names: read `global-metadata.dat` (magic `0xFAB11BAF`, version at offset 4)
  with a small stdlib Python reader; write `donnees\classes.txt`.
- AssetRipper 2.0.0 can export a whole Unity project if UnityPy is not enough.

## 4b. Unreal Engine
- List archives: `Content\Paks\*.pak` (legacy) and `*.utoc`/`*.ucas` (IoStore, UE4.26+ and UE5).
- Tools (GitHub releases, pinned): `repak` v0.2.3 (trumank/repak) lists and unpacks `.pak`;
  `retoc` v0.1.5 (trumank/retoc) converts IoStore to legacy (`retoc to-legacy`).
  `repak list <file.pak>` first: if it reports encryption, stop (scope).
- Unpack into `donnees\uasset\`, then inventory: maps are `*.umap` (under `Content\Maps` or
  similar), meshes `*.uasset` under mesh folders, textures `T_*.uasset`.
- Mesh and texture conversion: UE Viewer (umodel, last release for UE4.27) exports UE4 assets to
  glTF/PNG from the command line. For UE5, conversion needs FModel (GUI): say so in
  `CARTOGRAPHIE.md` with the exact folders to open, after doing every step you can do yourself.

## 4c. Others
Godot `.pck`: gdsdecomp. Unknown engine: magic bytes of the biggest files, then say what you found.

## 5. Report
Fill `CARTOGRAPHIE.md`, open the folder for the user, and give a short summary: engine, counts
per asset family, what is missing and why. If Blender is installed
(`C:\Program Files\Blender Foundation\*\blender.exe`), import one or two models and one map
(`blender -b --python <script>`) and save `.blend` files in `blender\`.
