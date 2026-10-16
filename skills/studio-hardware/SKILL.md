---
name: studio-hardware
description: >
  Embedded firmware, electronics and mechanical design for physical projects: STM32 (HAL/LL, CubeMX .ioc, arm-none-eabi toolchain), Arduino and ESP32 (arduino-cli, PlatformIO), wiring, buttons, displays, sensors, USB HID, power; PCB design in KiCad (schematic, ERC/DRC, Gerbers, BOM, assembly files); enclosures and parts in Autodesk Fusion or for 3D printing; flashing and debugging on real boards. Use it for any task that touches a microcontroller project, a circuit, a PCB, a CAD part or an enclosure — writing or fixing firmware, choosing a component, checking pinouts or voltage levels, preparing fabrication files, or designing a case — and for "la borne", "la carte", "le firmware", "le PCB", "le boîtier", "flasher", "souder", "brancher". Not for routine edits that don't depend on hardware behavior (renames, formatting, README), general conceptual questions, or web/app UI work.
metadata:
  domains: [embedded, electronics, cad]
---

# Studio hardware

Physical projects fail differently from software: a wrong pin or voltage can destroy a part, a regenerated file can erase code, and Claude cannot see the board. This skill is about working safely and verifiably within those limits. The user's own repos (`borne-arcade-stm32`, `veilleuse-escape-game`, `wifi-scope`, `base746`, `prepa-commande`…) are the best prior art: check them with studio-library before starting from scratch.

## 1. Identify the project's real toolchain

Look before assuming:
- `*.ioc` + `Core/` + `Drivers/` → STM32CubeMX/CubeIDE project (HAL). `Makefile` or `CMakeLists.txt` with an `arm-none-eabi` toolchain file → command-line build.
- `platformio.ini` → PlatformIO (`pio run`). `*.ino` / `sketch.yaml` → Arduino (`arduino-cli`).
- `.kicad_pro` / `.kicad_sch` / `.kicad_pcb` → KiCad. `.f3d` / `.f3z` / `.step` → Fusion / CAD exchange.

The session index shows what is installed right now (arm-none-eabi-gcc, arduino-cli, Fusion, KiCad…). If a task needs a missing tool (OpenOCD, stlink, STM32CubeIDE…), say so and propose the install (e.g. `brew install open-ocd stlink`) instead of working around it.

## 2. Firmware rules that prevent real damage

- **CubeMX-generated code**: only edit between `/* USER CODE BEGIN … */` and `/* USER CODE END … */`. Anything else is overwritten on the next code generation. Pin, clock and peripheral changes belong in the `.ioc` (tell the user to regenerate) rather than in generated init code.
- **Pins and voltage**: before using a pin, check the datasheet/reference manual for its alternate functions, whether it's 5V-tolerant (FT) on STM32, and its current limit. Never drive a 5V signal into a non-tolerant 3.3V pin; never source an LED or motor without the right resistor/driver. When unsure, ask for the exact board and part numbers instead of guessing.
- **Memory budget**: after every meaningful build, report flash and RAM use (`arm-none-eabi-size firmware.elf`: text+data = flash, data+bss = RAM; `arduino-cli compile` prints both) against the chip's capacity. On small parts (STM32F103 64–128 KB flash / 20 KB RAM; ATmega328P 32 KB / 2 KB) watch printf/float formatting, large buffers and C++ heap use.
- **Concurrency**: variables shared with ISRs are `volatile` and accessed atomically; keep ISRs short; no blocking calls (HAL_Delay, printf) in interrupts; check interrupt priorities when using HAL timebase + SysTick.
- **Inputs**: debounce buttons (timer-based or state machine, not delay loops); configure pull-ups/downs explicitly; think about what happens at power-on and when a cable is unplugged.
- **Robustness**: watchdog for anything unattended (escape-game props, arcade cabinets), brown-out handling, safe default state of outputs at boot.

## 3. Build, flash, debug: who does what

- Claude builds and reads warnings; new warnings are findings.
- **Flashing writes to a physical board**: the studio guard requires confirmation or the user's own action. Before asking, state which board, port and file, and what the user should see afterwards.
- Claude can't see LEDs, screens or motors. Ask the user for precise observations, and give them a serial log to read: `arduino-cli monitor -p <port> -c baudrate=115200`, or `screen /dev/cu.usbmodem* 115200` (quit with Ctrl-A then K). Add temporary, clearly marked debug output rather than guessing.
- Ports: `arduino-cli board list` or `ls /dev/cu.*`.

## 4. Electronics and PCB (KiCad)

Workflow: schematic → ERC clean → footprints checked against the real part (pin 1, package size, pitch) → layout → DRC clean against the fab's rules → outputs.

Review checklist before fabrication:
- decoupling capacitors close to each power pin; bulk capacitor at the power input
- solid ground plane, short return paths, no split ground under fast signals
- trace widths sized for current; clearances for any voltage above 50 V
- mounting holes and keep-outs matching the enclosure; connectors on the board edge, polarized where reversal is possible
- test points on power rails and key signals; silkscreen with labels, polarity and version
- fabrication outputs: Gerbers + drill files, BOM, and for assembly a position (CPL) file in the format the fab expects (JLCPCB, PCBWay… check their current docs)

Claude verifies and exports with `kicad-cli` (KiCad 10), without driving the GUI:
- checks: `kicad-cli sch erc --format json --exit-code-violations board.kicad_sch`, `kicad-cli pcb drc --schematic-parity --format json --exit-code-violations board.kicad_pcb`
- fabrication: `pcb export gerbers`, `pcb export drill`, `pcb export pos` (placement), `sch export bom`; also `ipc2581` / `odb` when the fab accepts them
- documentation and mechanics: `sch export pdf`, `pcb export step` (for the enclosure in Fusion), `pcb render` (PNG preview)
Run `kicad-cli <cmd> --help` for exact flags: they evolve between versions. Live editing of schematics or layouts (placement, routing) is the user's job in the KiCad GUI; an MCP server for that can be evaluated later.

## 5. Mechanical: Fusion and 3D printing

Claude drives Fusion through **Autodesk's official Fusion MCP Server** (built into Fusion, registered in Claude Code as `fusion`, in Claude Desktop as the "Autodesk Fusion" connector). It only answers while Fusion is open with Preferences > General > API > "Fusion MCP Server" enabled. If its tools are missing or fail to connect, ask the user to enable it rather than guessing.
- Read the design first (components, bodies, parameters) before changing anything; work in small, verifiable steps; prefer user parameters over hard-coded numbers so the part stays editable.
- Its execute tool runs arbitrary Python inside Fusion with the user's rights. Stick to the Fusion API (`adsk.core`, `adsk.fusion`); scripts that touch files, processes or the network outside it go through the studio guard's confirmation.
- Save or snapshot before large changes; use undo when a step goes wrong; never close a document with unsaved user work.
- Choosing the CAD path: Fusion when the project has a `.f3d` or the user names Fusion; otherwise code-driven CAD with the `text-to-cad:cad` skill (build123d, exports STEP/STL/3MF, works offline). Without either: design by specification, or a Fusion Python script the user runs (Utilities > Scripts and Add-Ins), and review exported STEP/STL dimensions.
- Printing: check printability with `text-to-cad:dfam-check`, slice with `text-to-cad:gcode` (needs OrcaSlicer), and send to the Creality K1C through the `printer3d` tool (Moonraker). Never `text-to-cad:bambu-labs`: there is no Bambu printer.

Rules of thumb for printed enclosures (FDM; adjust per printer and material): 0.2–0.4 mm clearance for sliding fits, ≥1.2–2 mm walls, screw bosses sized for heat-set inserts or self-tapping screws, chamfers instead of overhangs >45°, ventilation for regulators and LED drivers. Bring the PCB outline and component heights from KiCad (STEP export) into Fusion so holes and connectors line up the first time.

## 6. Safety

Flag clearly, and don't give step-by-step instructions without a warning, for: mains voltage (230 V), LiPo/Li-ion charging and protection, high-current motors and solenoids, heating elements, and anything worn on the body. Recommend a fused supply and a current-limited bench supply for first power-up of a new board.

## 7. Report

Say what was built and its flash/RAM numbers, what was verified on the computer (compile, ERC/DRC, dimensions), and what only the user can verify on the hardware, as a short list of things to try and observe.
