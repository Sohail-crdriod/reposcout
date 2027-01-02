"""Assemble the standalone Vercel app without copying caches or secrets."""

import json
import shutil
import tomllib
from pathlib import Path

root = Path(__file__).resolve().parents[1]
dest = root / "build/vercel"
shutil.copytree(
    root / "deploy/vercel",
    dest,
    dirs_exist_ok=True,
    ignore=shutil.ignore_patterns("__pycache__"),
)
package = root / "src/reposcout"
shutil.copytree(
    package,
    dest / "reposcout",
    dirs_exist_ok=True,
    ignore=shutil.ignore_patterns("__pycache__"),
)
public = dest / "public"
for filename in ("view.js", "style.css", "compass.png"):
    shutil.copy(root / "app" / filename, public)
initial = {
    "weights": tomllib.loads((package / "data/config.toml").read_text())["weights"],
    "report": json.loads((root / "app/example.json").read_text()),
}
(public / "initial.js").write_text("export default " + json.dumps(initial) + ";\n")
