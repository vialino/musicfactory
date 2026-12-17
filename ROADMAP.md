# Music Factory roadmap — studio-quality milestone

## Goal
Preserve approved compositions while moving from sequenced sample playback toward the sound of a recorded band. No generic synth substitutions in studio quality mode. Work in short phases, listen early, and make library decisions from auditions rather than specs.

## Phase 1 — ten independent tracks and quality foundation (implemented on this branch, Linux sample installation and browser tests passed)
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
- Separate Music_Factory_Guitar_Take_3.zip audition saved in Library. No ratings or approved default changes. Keep Rhodes. See latest checkpoint below. Windows plug-ins, vocals and Arturia remain unverified.

## Latest checkpoint — 17 December 2026, 96-bar render
- Installed and verified 160 pinned downloads using samples.json in this Linux workspace. Bundled FSBS, Darkblack/Babyblue, Big Rusty and Rhodes available. For a fresh install run python install_samples.py with network access. No external desktop plug-ins tested.
- Engine checks complete bass/drum file sets and referenced Rhodes files. Installer publishes via atomic replace. Ten unit tests and check_recovery.py passed.
- With Playwright and Chromium run python check_mix.py for eight bars, or python check_mix.py input.musicfactory new.wav to export the project and exercise ten tracks at its tempo and length. Test uses sampled guitar as imported audio in the vocal slot.
- Beautifully Unaware Studio at 158 BPM: five sounding parts, empty vocal. Original export, ten populated test tracks and track-ten solo all passed at 6,501,348 frames stereo 44.1 kHz. Playback start and exported duration checked. Library listening copy Beautifully_Unaware_Studio_Check.mp3 has +5.5 dB gain. No edits to user project or preset defaults.
- Next short cycle: compare Take 3 clean and lead guitar choices with the FSBS baseline on matched phrases. Keep Rhodes. No new defaults without listening ratings.

### Listening checkpoint — 17 December
Library files Instrument_AB.mp3, Music_Factory_Mixer.html and Beautifully_Unaware_AB.musicfactory use bars 25–32 at 158 BPM. Current sampled presets only. The standalone preview uses rendered stems with the studio mixer, temporary settings and extra A/B buttons. Verified Chromium playback, switches and WAV download at 390px. Editable session uses nine instrument tracks plus empty voice. Full studio project export and separate ten-track test passed. Await ratings before changing defaults. Take 3 external guitars remain separate.

### Take 3 integration checkpoint
Green 5 rhythm, 6 clean lead and 7 rock are playable. Standard 8 lead and 9 harmony require personal samples. Public download hit quota, so only routing was tested for 8 and 9 with substitute test data. No runtime fallback. Old preset IDs unchanged. Fresh source installs need full setup. Library Green_Session.musicfactory embeds the Take 3 solo as audio on track 8. Mute 8 and unmute 7 to audition the editable Green lead instead.
Linux setup and 12 tests passed. Chromium tested switching, save/reload, two exports and session recovery. Rhythm matched Take 3 closely, clean articulation now follows input notes. Next verify native Standard samples and Windows, then resume drum and bass auditions.


### Vocal 01 checkpoint
Optional guide_vocal.py uses local Kokoro ONNX with custom pitch and duration controls. Experimental guide only. Keep its dependencies separate. Library Vocal_Workbench.zip contains setup instructions and the private score. Rendered and verified a six-track session with a female vocal, Green rhythm and short accent responses. Existing bass and drum sample libraries with performance edits. Preserve the current Rhodes. Chromium verified six sources and stereo export, ten-track regression and solo. No new presets approved. Next review the chorus diction, vocal character and guitar space before deciding on a production singer.
