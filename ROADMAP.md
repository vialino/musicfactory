# Music Factory roadmap — studio-quality milestone

## Goal
Preserve approved compositions while moving from sequenced sample playback toward the sound of a recorded band. No generic synth substitutions in studio quality mode. Work in short phases, listen early, and make library decisions from auditions rather than specs.

## Phase 1 — ten independent tracks and quality foundation (implemented on this branch, pending full tests)
- Retain the original five slots for project compatibility; add/remove up to five extra instrument or audio slots. Each has its own preset, fader, pan, mute, solo, takes and stem.
- Local CLI/MCP accepts extra instrument tracks; existing input still works.
- Show per-track render progress.
- Opt-in Studio performance: deterministic instrument-specific timing, dynamics, strums and phrasing. Preserve the earlier take. Strict sample-bank check.
- Sampled guitar: tempo-based picking, gentle delayed vibrato on isolated sustained notes, cleaner Velvet tone in studio mode.
- Added regression tests; run the existing suite and verify on a real installation. JS syntax and actual validator checked for 5/10/11 tracks and invalid types. Full browser/audio tests are not yet verified.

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

## Handoff
Branch studio-quality-10-tracks; main remains untouched. Next session starts with tests and an eight-bar A/B guitar audition, not a full-song polish. Do not claim studio-grade sound until the user hears and approves it.
