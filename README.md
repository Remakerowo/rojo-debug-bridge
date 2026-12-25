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

Status: offline fixtures only. Requires independent Studio integration testing before production use.

## Experimental live receiver

```sh
python3 live.py --sourcemap examples/sourcemap.json --json
```

The token is generated at each launch, printed to stderr, and is not persistent. The receiver only listens on IPv4 loopback; it validates Host, rejects browser Origin headers, authenticates logs, bounds each batch, and emits JSONL suitable for tooling. It does not execute log text or send anything to an AI provider. Logs may contain sensitive application data; review before sharing them.

`studio/Bridge.plugin.lua` is a prototype Studio plugin source. In a **disposable unpublished place**, create a Script containing the source, save it as a local plugin using Studio's supported workflow, then remove the test Script from the place. Open its toolbar widget, paste the receiver token, and explicitly start streaming. The plugin uses the default receiver port 32197; don't change the CLI port for this test. Approve the loopback HTTP permission only if Studio requests it and you intend to stream logs. Stop after the test; a failed request stops the stream instead of retrying. The plugin source has not been executed inside Roblox Studio here; its API compatibility, host permissions, and capture coverage (especially client/server test sessions) are unresolved.

### Test scenario
In a temporary Rojo project, add a script that deliberately errors. Generate its sourcemap, connect the receiver, and verify the exact filename/line in the terminal. Then test an ordinary message, an ambiguous path, receiver shutdown, and restarting the plugin. Remove the deliberate error after the test. No publishing or live game required.

## Verification and contribution
The offline and HTTP-receiver tests deliberately exercise unmapped/ambiguous names, incorrect tokens, suspicious Host and Origin headers, malformed batches, unsafe paths and terminal control characters. GitHub Actions configuration is included but no hosted CI success is claimed. The plugin has not yet been executed in Roblox Studio. The prototype is MIT-licensed and independent; before proposing an upstream PR, discuss scope and integrate with Rojo's actual CLI/plugin architecture, and verify in a disposable Studio project. Existing VS Code log-sync plugins are alternatives rather than dependencies.
