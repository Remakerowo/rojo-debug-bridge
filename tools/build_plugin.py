"""Build a local Roblox Studio plugin model with an existing Rojo CLI."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist" / "RojoDebugBridge.rbxm")
    args = parser.parse_args()
    rojo = shutil.which("rojo")
    if not rojo:
        parser.error("Rojo is required (https://rojo.space/docs/)")
    target = args.output.resolve()
    if target.suffix.lower() != ".rbxm":
        parser.error("output must end in .rbxm")
    target.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="rojo-debug-bridge-") as temp:
        directory=Path(temp)
        shutil.copyfile(ROOT/"studio/Bridge.plugin.lua",directory/"Bridge.server.luau")
        project={"name":"Rojo Debug Bridge","tree":{"$className":"Folder","Bridge":{"$path":"Bridge.server.luau"}}}
        (directory/"default.project.json").write_text(json.dumps(project),encoding="utf-8")
        subprocess.run([rojo,"build",str(directory/"default.project.json"),"-o",str(directory/"RojoDebugBridge.rbxm")],check=True)
        shutil.copyfile(directory/"RojoDebugBridge.rbxm",target)
    print(target)

if __name__ == "__main__":
    main()
