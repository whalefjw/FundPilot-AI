"""Bundle the core so plugin installation never relies on ../ outside its root."""

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build():
    plugin = ROOT / "plugins/fundpilot"
    runtime = plugin / "runtime/fundpilot"
    runtime.mkdir(parents=True, exist_ok=True)
    hashes = {}
    for source in sorted((ROOT / "src/fundpilot").glob("*.py")):
        shutil.copyfile(source, runtime / source.name)
        hashes[source.name] = hashlib.sha256(source.read_bytes()).hexdigest()
    with (plugin / "runtime/source-hashes.json").open("w", encoding="utf-8", newline="\n") as stream:
        json.dump(hashes, stream, indent=2, sort_keys=True)
        stream.write("\n")
    return plugin


if __name__ == "__main__":
    print(build())
