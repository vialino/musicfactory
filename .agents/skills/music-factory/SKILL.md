---
name: music-factory
description: Set up Music Factory in this checkout, compose or revise instrumental arrangements, create editable .musicfactory sessions and render stereo WAV previews using the local instrument engine. Use when a user asks to make music with Music Factory or troubleshoot its setup.
---

Work from the Music Factory repository root containing launch.py. Use the local CLI directly. No MCP registration is necessary.

## Setup

Follow AGENTS.md for setup if requested or if .venv lacks the required packages. Use --setup for a verified install. Respect an offline or basic request. The bundled FSBS electric guitar works in basic mode. Never upload recordings or install third-party plugins automatically. Report which sample banks are actually active with the CLI below.

## Compose and render

Use .venv/Scripts/python.exe on Windows or .venv/bin/python elsewhere as PYTHON. Run PYTHON compose.py --instruments to check local sounds. Pipe a single UTF-8 JSON object to PYTHON compose.py to create an editable project and a matching stereo WAV. The command returns both output paths. Use --project-only to skip audio when appropriate.

Supply an integer bpm from 50 through 220 and one or more arrays named guitar, bass, keys or drums. Each note is [zero-based start beat, integer MIDI pitch, length in beats, integer velocity 1–127]. Use 4/4, positive lengths of at least 1/480 beat, at most 1024 notes per instrument, 120 bars and five minutes. The last note determines the final bar. Guitar accepts 28–88, bass 16–72. Keep keys within piano range. Drum pitches are 36 kick, 37 side stick, 38 snare, 41 low tom, 42 hat, 45 mid tom, 47 high tom and 49 crash.

For longer pieces generate events programmatically in a temporary script outside tracked source. Shape phrasing, dynamics and transitions around the requested style. For revisions use only the selected project's MIDI notes and tempo. Preserve the original. This CLI creates a fresh arrangement and cannot carry over recorded audio, lyrics or mix edits. Use the browser studio for those.

Check the returned files, report any fallback sounds and link the results. Open a session with Studio's Open button. Do not replace browser autosave or start microphone capture without the user's direction.
