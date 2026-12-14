# Music Factory setup for Codex

When asked to install Music Factory, run setup from this repository. Leave the user's other projects, global Python packages and MCP configuration untouched unless they ask you to connect MCP.

1. On Windows run `.\Start.cmd --setup`. It checks the project environment, the Windows Python launcher and a compatible Codex runtime. On macOS or Linux run `python3.12 -I launch.py --setup` or use Python 3.11. If the launcher misses a compatible interpreter, call it by absolute path with `-I launch.py --setup`.
2. If no compatible Python exists, help install 64-bit Python 3.12 with pip and venv using the OS package manager or python.org. Explain any system changes first. On Windows with winget use `winget install --id Python.Python.3.12 --exact --scope user --source winget`. Then retry setup.
3. Setup installs pinned wheels into .venv, checks dependencies, verifies sound files, and runs tests. Do not disable hash or TLS checks. Exit 2 after successful tests means optional samples failed. Report that clearly and retry the download or offer `--setup --basic`. Standard Guitar requires a separate personal download per README.
4. Report test results and how to start the studio. On Windows use Start.cmd. On macOS or Linux use `.venv/bin/python -I launch.py`. Do not publish or upload files.
5. If asked to connect Codex, follow README using the absolute interpreter and script paths printed by setup. Check for an existing music-factory entry before registering. Verify with `codex mcp list` and tell the user to reopen Codex if needed.

For Spanish speakers, follow LEEME.md and explain setup and results in Spanish. The music-factory skill works directly, without registering MCP.
