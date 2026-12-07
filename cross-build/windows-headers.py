"""Expose Windows' case-insensitive include paths inside the build container."""

import json
from pathlib import Path, PurePosixPath
import sys


def directory(path: Path, container_path: PurePosixPath) -> dict:
    # xwin has case aliases of its own. Use the real file when both names exist.
    children = {}
    for child in sorted(path.iterdir(), key=lambda entry: (entry.is_symlink(), entry.name)):
        if child.name != ".git":
            children.setdefault(child.name.casefold(), child)

    contents = []
    for child in children.values():
        internal = container_path / child.name
        if child.is_dir() and not child.is_symlink():
            contents.append(directory(child, internal))
        elif child.is_file():
            contents.append({
                "type": "file",
                "name": child.name,
                "external-contents": str(internal),
            })
    return {"type": "directory", "name": path.name, "contents": contents}


project = Path(sys.argv[1])
roots = []
for name in ("src", "sdk/include", ".build/xwin/sdk"):
    container = PurePosixPath("/work") / name
    root = directory(project / name, container)
    root["name"] = str(container)
    roots.append(root)

# Use real spellings in depfiles so Ninja can stat the included files.
overlay = {"version": 0, "case-sensitive": False, "roots": roots}
output = project / ".build/windows-headers.json"
contents = json.dumps(overlay)
if not output.exists() or output.read_text(encoding="utf-8") != contents:
    output.write_text(contents, encoding="utf-8")
