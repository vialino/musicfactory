# Threat model and safe operation

## Scope and trust boundaries

One person runs an extracted copy on a trusted workstation. The launcher fetches Python wheels and sample files. The browser sends notes and MIDI to a loopback renderer. Audio recordings, mix settings and lyrics live in browser memory, IndexedDB and explicit downloads. A separate local MCP process receives structured arguments over stdio and writes new files. A user must explicitly open them. No cloud backend or telemetry is part of the application.

Protect recordings, projects, microphone access, the operating system, sample licenses and availability. Assume hostile web pages, malformed imports, misleading AI instructions and compromised upstream downloads. Trust the OS, local account, browser, Python installation, repository checkout and MCP client. Local malware and malicious browser extensions can bypass these boundaries.

| Threat | Control | Remaining exposure |
| --- | --- | --- |
| Cross-site requests, DNS rebinding and framing | IPv4 loopback only, exact Host, same-origin POST, no CORS, frame ancestors disabled, fixed routes including local performance shaping | Local processes can forge headers. Never tunnel, proxy or expose this port. |
| File disclosure or script injection | Explicit static file map, no directory browsing, escaped labels, restrictive script policy, no project-controlled sample paths | Other processes can reuse the same browser origin after shutdown. Use a private OS account and clear site storage after backing up. |
| Malicious agent instructions | Two tools, fixed numeric schema checks, random exclusive filenames, 100-entry folder cap, bounded input (512 KiB), ten-track cap, no shell or file-reading tool | The client has its own permissions. Review actions and avoid giving it unrelated filesystem access. |
| Untrusted MIDI, compressed audio or excessive note counts | Request byte limits, five-minute render limit, one render at a time, project validation and import sizes | Decoding and large mixes can still exhaust memory or CPU. Native codecs and parsers may contain bugs. Open only trusted files. |
| Supply chain compromise | Fixed package versions, binary wheels, isolated environment, HTTPS, size and digest checks on downloaded samples, selective archive extraction | Wheels rely on the package index. Hashes cannot protect a compromised checkout. Review changes and keep dependencies patched. |
| Accidental sharing | Blank initial state, separate browser database, ignored local caches and generated files, microphone confirmation and browser permission | Project exports include previous takes. Share the GitHub link or a reviewed WAV. Never send a working directory. |

## Validation and response

Run the test suite after updates. With a fresh browser profile, check that the studio starts blank, asks before recording and exports a playable mix. Check that the network panel shows only loopback traffic while editing. Verify that an unrelated origin cannot POST and that the MCP tool list contains only instruments and create_project.

If anything looks wrong, stop the server, disable the MCP entry, revoke microphone access, preserve evidence privately and reinstall from a reviewed revision in a new directory. Report vulnerabilities through GitHub private vulnerability reporting when available. Avoid posting recordings, projects, secrets or exploit details publicly.

Design reference: [MCP security best practices](https://modelcontextprotocol.io/specification/2025-06-18/basic/security_best_practices).
