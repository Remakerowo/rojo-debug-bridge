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
