"""Local, dependency-free Roblox Studio log resolver for Rojo sourcemaps."""
import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path, PurePosixPath

FRAMES = (
    re.compile(r"^Script ['\"](?P<path>.+?)['\"], Line (?P<line>\d+)(?P<tail>.*)$"),
    re.compile(r"^(?P<path>[\w. /-]+):(?P<line>\d+):(?P<tail>.*)$"),
)

class Sourcemap:
    def __init__(self, root):
        self.paths = defaultdict(set)
        self._walk(root, ())

    def _walk(self, node, ancestors):
        if not isinstance(node, dict) or not isinstance(node.get("name"), str):
            raise ValueError("invalid sourcemap node")
        parts = (*ancestors, node["name"])
        candidates = node.get("filePaths", [])
        if not isinstance(candidates, list):
            raise ValueError("filePaths must be an array")
        for path in candidates:
            if isinstance(path, str) and path.lower().endswith((".lua", ".luau")):
                # Never resolve by basename: two instances can share a name.
                # Reject absolute/traversing paths in reports. A sourcemap is input, not authority.
                portable = path.replace("\\", "/")
                if PurePosixPath(portable).is_absolute() or ".." in PurePosixPath(portable).parts or re.match(r"^[A-Za-z]:", portable):
                    continue
                if any(ord(ch) < 32 or ord(ch) == 127 for ch in portable):
                    continue
                keys = [".".join(parts)]
                if len(parts) > 1:
                    keys += [".".join(parts[1:])]
                for key in keys:
                    self.paths[key].add(portable)
        children = node.get("children", [])
        if not isinstance(children, list):
            raise ValueError("children must be an array")
        for child in children:
            self._walk(child, parts)

    @classmethod
    def from_file(cls, path):
        with open(path, encoding="utf-8") as handle:
            return cls(json.load(handle))

    def resolve(self, path):
        matches = sorted(self.paths.get(path, ()))
        if len(matches) != 1:
            return {"status": "ambiguous" if matches else "unmapped", "candidates": matches}
        return {"status": "mapped", "file": matches[0]}


def resolve_message(message, sourcemap, level="unknown"):
    if not isinstance(message, str):
        raise ValueError("message must be a string")
    result = {"message": message, "level": level, "status": "unmapped"}
    for pattern in FRAMES:
        match = pattern.match(message)
        if match:
            result.update(instance=match["path"], line=int(match["line"]))
            result.update(sourcemap.resolve(match["path"]))
            break
    return result


def format_record(record):
    if record["status"] == "mapped":
        return f"{terminal_safe(record['file'])}:{record['line']}: {terminal_safe(record['message'])}"
    return f"[{record['status']}] {terminal_safe(record['message'])}"


def terminal_safe(value):
    # No control sequences, bidi formatting or spoofed extra terminal lines.
    import unicodedata
    return "".join(ch if unicodedata.category(ch) not in {"Cc", "Cf", "Cs"} else f"\\u{ord(ch):04x}" for ch in value)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sourcemap", required=True, type=Path)
    parser.add_argument("--json", action="store_true", help="emit one JSON object per line")
    args = parser.parse_args(argv)
    try:
        mapping = Sourcemap.from_file(args.sourcemap)
    except (OSError, ValueError) as exc:
        parser.error(f"sourcemap: {exc}")
    for line in sys.stdin:
        record = resolve_message(line.rstrip("\r\n"), mapping)
        print(json.dumps(record, ensure_ascii=True) if args.json else format_record(record))
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
