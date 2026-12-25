# Rojo Debug Bridge (experimental)
Local, offline source-path resolution for Roblox Studio output, inspired by [Rojo issue #1277](https://github.com/rojo-rbx/rojo/issues/1277). Independent community prototype; not affiliated with Roblox or Rojo, not yet integrated into `rojo serve`.

## Offline quick start
Requirements: Python 3.10+; no third-party Python packages.

```sh
python3 bridge.py --sourcemap examples/sourcemap.json < examples/output.txt
python3 bridge.py --sourcemap examples/sourcemap.json --json < examples/output.txt
python3 -m unittest discover -s tests -v
```

For a Rojo project, generate a fresh sourcemap using its normal sourcemap command. Pass that file instead of the example. The resolver maps full instance paths; ambiguous or missing mappings remain explicit rather than guessing. It never opens source code files or executes any log content.

Status: offline fixtures and loopback HTTP receiver tests pass. Requires independent Studio integration testing before production use.

## Experimental live receiver

```sh
python3 live.py --sourcemap examples/sourcemap.json --json
```

The token is generated at each launch, printed to stderr, and is not persistent. The receiver only listens on IPv4 loopback; it validates Host, rejects browser Origin headers, authenticates logs, bounds each batch, and emits JSONL suitable for tooling. It does not execute log text or send anything to an AI provider. Logs may contain sensitive application data; review before sharing them.

`studio/Bridge.plugin.lua` is a prototype Studio plugin source. In a **disposable unpublished place**, create a Script containing the source, save it as a local plugin using Studio's supported workflow, then remove the test Script from the place. Open its toolbar widget, paste the receiver token, and explicitly start streaming. The plugin uses the default receiver port 32197; don't change the CLI port for this test. Approve the loopback HTTP permission only if Studio requests it and you intend to stream logs. Stop after the test; a failed request stops the stream instead of retrying. The plugin source has not been executed inside Roblox Studio here; its API compatibility, host permissions, and capture coverage (especially client/server test sessions) are unresolved.

### Test scenario
In a temporary Rojo project, add a script that deliberately errors. Generate its sourcemap, connect the receiver, and verify the exact filename/line in the terminal. Then test an ordinary message, an ambiguous path, receiver shutdown, and restarting the plugin. Remove the deliberate error after the test. No publishing or live game required.

## Verification and contribution
The offline and HTTP-receiver tests deliberately exercise unmapped/ambiguous names, incorrect tokens, suspicious Host and Origin headers, malformed batches, unsafe paths and terminal control characters. The automated Python suite also passed in [GitHub Actions on the alpha revision](https://github.com/Remakerowo/rojo-debug-bridge/actions/runs/51736014422). The plugin has not yet been executed in Roblox Studio. The prototype is MIT-licensed and independent; before proposing an upstream PR, discuss scope and integrate with Rojo's actual CLI/plugin architecture, and verify in a disposable Studio project. Existing VS Code log-sync plugins are alternatives rather than dependencies.

## Downloadable alpha test kit

Download the [v0.1.0-alpha source archive](https://github.com/Remakerowo/rojo-debug-bridge/archive/refs/tags/v0.1.0-alpha.zip) and extract it. The `dist/` folder contains a local plugin model (`RojoDebugBridge.rbxm`), a disposable test place (`BridgeDemo.rbxlx`) and its real Rojo-generated sourcemap. Built with Rojo 7.8.1. These are **alpha test artifacts**, not a claim that Studio live streaming works. No published experience is needed.

1. Open a terminal at the extracted repository root, then start the receiver from the demo project directory:
   ```sh
   cd demo
   python3 ../live.py --sourcemap ../dist/demo-sourcemap.json --json
   ```
   The sourcemap paths are relative to `demo/`, so `src/BridgeFixture.server.luau` resolves from this working directory.
2. Open `dist/BridgeDemo.rbxlx` in Roblox Studio as a separate local place. Use Studio's Plugins folder control to find its local plugin folder. There, copy `dist/RojoDebugBridge.rbxm` (never overwrite an existing plugin). Studio may require a normal plugin reload or restart; save your work first.
3. Open the Debug Bridge toolbar widget; paste the receiver's temporary token and click Start streaming. If a local HTTP permission prompt appears, review the destination and allow only if you intend to send test output to localhost.
4. Run the disposable place and verify the deliberate marker `ROJO_DEBUG_BRIDGE_FIXTURE_ERROR` appears in Studio Output and in the receiver, with a mapped file `src/BridgeFixture.server.luau` and line `2`. From `demo/`, open that file to confirm line 2 contains the deliberate error. The packaged fixture tests server output only; client output and clickable integration inside `rojo serve` are separate, unverified work. Stop the plugin and receiver, then remove only the temporary plugin if desired.

To rebuild the model and fixture (requires installed Rojo):
```sh
python3 tools/build_plugin.py
rojo build demo/default.project.json -o dist/BridgeDemo.rbxlx
rojo sourcemap demo/default.project.json -o dist/demo-sourcemap.json
```

### Current verification
17 Python tests passed on the cloud and macOS. Rojo successfully built the plugin model and demo place and generated a sourcemap on macOS. An attempt to automate Studio's separate-place CLI launch exited before executing the fixture, so the real plugin/playtest path is explicitly **not verified**. No production project was changed. Please report compatibility results from a disposable place.
