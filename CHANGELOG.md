# Changes

## 0.1.0-alpha
- Resolve exact Studio error and stack paths from a Rojo sourcemap; report unmapped or ambiguous entries.
- Add authenticated loopback log receiver with bounded JSON batches and an experimental Studio plugin.
- Reject unsafe source paths, escape terminal controls, and add regression tests and CI configuration.
- Fixture and loopback testing only; Roblox Studio end-to-end test and upstream Rojo integration remain open.

## Alpha test kit
- Add a repeatable Rojo build script, downloadable local-plugin model, deliberately failing Studio place, and generated sourcemap.
- Verify build and 17 Python tests on macOS; the automated Studio CLI launch did not complete, so end-to-end integration is still unverified.
