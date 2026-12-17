# Music Factory

[Español · Instalación y uso](LEEME.md)

Make a track in a local browser studio. Edit MIDI on a grid, vary a performance, record vocals, mix up to ten tracks and export stems or a stereo WAV. The studio opens empty on first use. No account, AI subscription, API key or separate audio service is required.

## Windows quick install

[Download Install-Music-Factory.cmd](https://github.com/vialino/musicfactory/releases/download/v1.1.0/Install-Music-Factory.cmd) and double-click it. Review any prompts from Windows. This is an unsigned Windows script. [Inspect the source](Install-Music-Factory.cmd) before running it.

The installer verifies the versioned app ZIP, installs in `%LOCALAPPDATA%\MusicFactory\1.1.0`, sets up a private Python environment, downloads the instrument libraries, and runs tests. It can install Python 3.12 for the current user via WinGet if needed. Internet access is required for setup. No Git or MCP configuration is required.

The studio opens in your browser. Keep its terminal open while working. If the Codex command is available, setup also requests that Codex open the installed folder. Otherwise open that folder manually in Codex to use the skill. Sign-in and workspace trust prompts may appear. Later, use **Music Factory 1.1.0** in the Start menu.

## Use the Music Factory skill in Codex

If you already installed the app, use its folder. Otherwise [download the ZIP](https://github.com/vialino/musicfactory/archive/refs/heads/main.zip), extract it, and open the extracted folder containing Start.cmd in Codex. Paste this request.

> Use $music-factory to install missing dependencies, check the available instruments, then create an eight-bar guitar groove at 110 BPM. Give me the editable project and a WAV preview.

The repository includes a Codex skill in .agents/skills/music-factory. No MCP registration is needed. If the skill is missing from the picker, reopen the folder or ask Codex to read .agents/skills/music-factory/SKILL.md directly. Review any installation or network prompts. Setup uses a private Python environment. Windows can use a compatible Python bundled with Codex when available. Standard Guitar is optional and requires a separate download.

For setup and tests without opening a browser, run `.\Start.cmd --setup` on Windows or `python3.12 -I launch.py --setup` on macOS or Linux. Add `--basic` to skip optional sample downloads.

## Manual start

1. Install 64-bit [Python 3.11 or 3.12](https://www.python.org/downloads/) with pip and venv. On Windows include the Python launcher. For Python 3.12 substitute 3.12 in the commands below.
2. If you already installed the app, use its folder. Otherwise [download the ZIP](https://github.com/vialino/musicfactory/archive/refs/heads/main.zip) and extract it to a private, writable folder. Alternatively clone this repository.
3. On Windows double-click **Start.cmd**. On macOS or Linux run `python3.11 launch.py` from the extracted directory. Keep the terminal open. First launch downloads pinned Python wheels and public sound libraries. Use `python3.11 launch.py --basic` (Windows `py -3.11 launch.py --basic`) to skip sample downloads.
4. Open [the studio](http://127.0.0.1:18764/) in Chrome or Edge if it doesn't open automatically. Click a track and choose **Edit notes** or **Import**. Press Space to play. Use headphones for recording. Stop the server with Ctrl+C.

After installation, playback and rendering work offline. To retry a failed sample download, restart the launcher. For a different computer, use a fresh download. Virtual environments are machine specific.

**Save project** includes recordings and earlier takes. Autosave holds one session in this browser profile. Save before opening another project or clearing site data. Use **Export WAV** to share only the audible mix. Projects are limited to ten tracks, five minutes, 4096 notes per instrument and 128 MiB per imported project. Large sessions with take history can exceed this import limit.

## Ten tracks and studio performances

Existing five-track projects open unchanged. Select a track and choose **Add track** to add another guitar, bass, keyboard, drum or audio/vocal slot, up to ten tracks. Additional tracks have independent presets, mixing and takes. Exported stems include the track number. The first five slots remain for backward compatibility. During project load, rendering progress is shown per track.

**Studio performance** is an opt-in, deterministic edit of note timing, accents and duration based on the instrument and shared groove. Earlier takes preserve the original. It is not a new sample library or a substitute for live recording. In this mode, the renderer refuses missing sample banks. Existing tracks are not changed automatically.

## Sounds

The installer verifies SHA-256 hashes for Big Rusty Drums, Black and Blue Basses, jRhodes3d and three cabinet responses. See [credits and sources](CREDITS.md). The studio uses a simple synthesizer for missing libraries in ordinary mode. Studio performance refuses synthesis when a sample bank is missing.

The included FreePats FSBS electric guitar plays immediately, even in basic mode. Its five presets use 122 bridge-pickup recordings across 19 sampled pitches, with alternating takes and softer attacks where available. The included amp uses filter-based cabinet processing when the optional impulse responses are absent.

To switch to an alternative guitar bank, download [Standard Guitar](https://unreal-instruments.wixsite.com/unreal-instruments/standard-guitar) directly under its terms. The supported 2019 archive has SHA-256 `0777b8cbbfe2fe79e843fa6c2c24ab300c2d5a538d46f4d970f057979f87fee0`. Verify with Get-FileHash or sha256sum. Extract the original folder into .cache so that .cache/UI_Standard_Guitar/Samples/Sus_Down exists. Restart the studio. Keep samples private.

## Optional local MCP

The standalone Python standard-library server uses stdio. Register it separately on each computer in a local MCP client such as [Codex](https://developers.openai.com/codex/mcp/). For example, after launch, run this from the extracted directory in PowerShell.

~~~powershell
codex mcp add music-factory -- (Resolve-Path .venv/Scripts/python.exe).Path -I (Resolve-Path factory_mcp.py).Path
codex mcp list
~~~

On macOS or Linux use the following command.

~~~sh
codex mcp add music-factory -- "$PWD/.venv/bin/python" -I "$PWD/factory_mcp.py"
~~~

Alternatively set the client command to the absolute Python executable path and arguments to `["-I", "/absolute/path/to/factory_mcp.py"]`. Restart the client. Keep tool approval enabled.

Ask the client to use **instruments**, then **create_project** to write a four-bar groove at 110 BPM with keys, drums and bass. Choose **Open** in the studio and select the returned file from generated/. Each call produces a fresh project. Move files elsewhere before the folder reaches 100 entries. The tools cannot open sessions, read recordings, operate the microphone or publish music. This local server has no hosted ChatGPT endpoint. The AI client may send your prompt and tool data to its provider.

## Checks

Run `.venv/Scripts/python.exe -m unittest -v` on Windows or `.venv/bin/python -m unittest -v` elsewhere. See the [threat model](SECURITY.md) before importing files or connecting an agent.

### Take 3 guitar presets
Run setup again after upgrading. Full setup downloads the pinned Karoryfer Black and Green Guitars archive (about 460 MiB) and extracts only Green. Select a guitar track and choose the instrument from the dropdown. Old IDs 0–4 are unchanged. Use 5 for Green Rhythm, 6 for Green Clean Lead or 7 for Green Rock Lead. Set guitar_preset for the primary guitar or preset on extra_tracks in the CLI and MCP.

8 Standard Rock Lead and 9 Standard Harmony require the separate personal Standard Guitar installation above, including the Legacy_Samples Hammer-On and Pull-Off folders. Supply your own harmony notes on a separate track. Rock presets add a small attack scoop and vibrato. They do not reconstruct recorded pitch bends. Missing banks are disabled. The Green rock tone is a distinct alternative.
