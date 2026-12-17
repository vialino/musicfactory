---
name: music-factory
description: Set up Music Factory in this checkout, compose or revise instrumental arrangements, create editable .musicfactory sessions and render stereo WAV previews using the local instrument engine. También para componer música, crear canciones y exportar mezclas en español. Use when a user asks to make music with Music Factory or troubleshoot its setup.
---

Work from the Music Factory repository root containing launch.py. Use the local CLI directly. No MCP registration is necessary.

## Setup

Follow AGENTS.md for setup if requested or if .venv lacks the required packages. Use --setup for a verified install. Respect an offline or basic request. The bundled FSBS electric guitar works in basic mode. Never upload recordings or install third-party plugins automatically. Report which sample banks are actually active with the CLI below.

## Compose and render

Use .venv/Scripts/python.exe on Windows or .venv/bin/python elsewhere as PYTHON. Run PYTHON compose.py --instruments to check local sounds. Pipe a single UTF-8 JSON object to PYTHON compose.py to create an editable project and a matching stereo WAV. The command returns both output paths. Use --project-only to skip audio when appropriate.

Supply an integer bpm from 50 through 220 and one or more arrays named guitar, bass, keys or drums. Each note is [zero-based start beat, integer MIDI pitch, length in beats, integer velocity 1–127]. Use 4/4, positive lengths of at least 1/480 beat, at most 4096 notes per instrument, 120 bars and five minutes. Add up to five extra instrument tracks via extra_tracks, each with part, notes and optional preset (e.g. guitar preset 1 for Velvet). Existing five-slot projects are preserved. The last note determines the final bar. Guitar accepts 28–88, bass 16–72. Keep keys within piano range. Drum pitches are 36 kick, 37 side stick, 38 snare, 41 low tom, 42 hat, 45 mid tom, 47 high tom and 49 crash.

For longer pieces generate events programmatically in a temporary script outside tracked source. Shape phrasing, dynamics and transitions around the requested style. For revisions use only the selected project's MIDI notes and tempo. Preserve the original. This CLI creates a fresh arrangement and cannot carry over recorded audio, lyrics or mix edits. Use the browser studio for those.

Check the returned files, report any fallback sounds and link the results. Open a session with Studio's Open button. Do not replace browser autosave or start microphone capture without the user's direction.

## Language

Respond in the user’s language. For Spanish requests use LEEME.md, Spanish studio labels and natural musical terminology. Interpret compases as bars, pulsos as beats and Do Re Mi Fa Sol La Si as C D E F G A B. Keep CLI flags, JSON keys, paths, lyrics and project titles unchanged. The language selector in the studio header switches between Español and English.

Check compose.py --instruments first. Use guitar_preset on the main guitar and preset on extra tracks. Green Rhythm 5, Green Clean Lead 6, Green Rock Lead 7. Standard Rock Lead 8 and Harmony 9 require a personal bank. Write harmony notes separately.
