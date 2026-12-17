# Music Factory roadmap — studio-quality milestone

## Goal
Preserve approved compositions while moving from sequenced sample playback toward the sound of a recorded band. No generic synth substitutions in studio quality mode. Work in short phases, listen early, and make library decisions from auditions rather than specs.

## Phase 1 — ten independent tracks and quality foundation (implemented on this branch, core tests passed, full installation pending)
- Retain the original five slots for project compatibility; add/remove up to five extra instrument or audio slots. Each has its own preset, fader, pan, mute, solo, takes and stem.
- Local CLI/MCP accepts extra instrument tracks; existing input still works.
- Show per-track render progress.
- Opt-in Studio performance: deterministic instrument-specific timing, dynamics, strums and phrasing. Preserve the earlier take. Strict sample-bank check.
- Sampled guitar: tempo-based picking, gentle delayed vibrato on isolated sustained notes, cleaner Velvet tone in studio mode.
- See the recovery checkpoint below for test coverage.

## Phase 2 — eight-bar blind auditions (next)
Use Beautifully Unaware, 158 BPM, same notes/arrangement. Compare current rendering, studio performance, and higher-quality sample libraries. Start with guitar, then drums, then bass. Use real sample banks only. User ratings decide KEEP/MEH/REJECT for each instrument. Do not select defaults by library size alone.
- Guitar: audition Standard Guitar under its original download/license terms against bundled FSBS; assess actual chord playability, pick direction, damping, bends, slides, vibrato, amp/cabinet response. Consider a licensed articulation-capable plugin and a local amp modeller.
- Drums: compare human-performed grooves and kits with velocity layers, round robins, open/closed hat, cymbal and room channels.
- Bass: audition natural finger attacks, releases, slides and muted notes; keep the playable bass arrangement. Consider recorded DI tracks.
- Keys: keep Rhodes unless the audition establishes a better option.
- Do not redistribute restricted libraries, recordings or private projects in GitHub.

## Phase 3 — professional rendering and production
After audition approval, evaluate local plugin host (e.g. REAPER or a supported VST3 host) with an adapter for articulations and offline stems. Record or import human performances where appropriate. Add shared room, mix automation, render caching and memory profiling for ten populated tracks. Keep the existing renderer as a separate fallback mode, not a silent fallback in studio mode.

## Phase 4 — voice and direct ChatGPT integration
Independent vocal slot, realistic singing engine audition, explicit licensing and user approval. Secure opt-in integration without exposing the loopback server or requiring Codex tokens.

## Handoff — 17 December 2026
Branch studio-quality-10-tracks. Keep main unchanged. Commit short, tested increments and record the next step here before long renders.

- Nine Python tests passed on Linux with bundled FSBS (122 sample hashes checked). Node syntax passed. Optional Playwright regression via python check_recovery.py passed on headless Chromium with ten tracks, pagehide and two failed reloads. Install Playwright and its Chromium separately for this developer check.
- Beautifully Unaware Studio (96 bars, six tracks, 158 BPM) validated. A missing optional bank blocked full playback. Recovery exported matching project JSON. Autosave stays off in rescue mode until reload. No diagnosis of the chat interruption.
- Separate Music_Factory_Guitar_Take_3.zip audition saved in Library. No ratings or approved default changes. Keep Rhodes. Next verify the complete sample installation and ten populated tracks under load, then continue guitar comparisons. Windows plug-ins, vocals and Arturia remain unverified.
