#!/usr/bin/env python3
"""Assemble a clean static deploy artifact from an explicit public allowlist.

Build inputs (research, scripts, functions) must never be deployed as public files.
"""
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC_DIRS = ("tools", "compare", "alternatives", "category", "best", "goals", "authors", "assets")
PUBLIC_ROOT = ("robots.txt", "sitemap.xml", "llms.txt", "llms-full.txt", "indexnow-key.txt")
RUNTIME_DATA = ("tools-v1.json", "decision-engine-config.json", "decision-engine-bundle.json")


def build(root=ROOT):
    root = Path(root).resolve()
    output = root / "dist"
    # Validate required inputs before replacing any previous artifact.
    for name in RUNTIME_DATA:
        value = json.loads((root / "data" / name).read_text(encoding="utf-8"))
        if name == "decision-engine-bundle.json" and not value.get("tools"):
            raise ValueError("Refusing to publish an empty decision bundle")
    if output.is_symlink():
        raise ValueError("Artifact output must not be a symlink")
    if output.exists():
        shutil.rmtree(output)
    output.mkdir()
    for folder in PUBLIC_DIRS:
        source = root / folder
        if source.exists():
            # Public source trees are expected to contain no symlinks.
            if any(p.is_symlink() for p in source.rglob("*")):
                raise ValueError(f"Unexpected symlink in public tree: {folder}")
            shutil.copytree(source, output / folder)
    for path in list(root.glob("*.html")) + [root / name for name in PUBLIC_ROOT]:
        if path.is_file() and not path.is_symlink():
            shutil.copy2(path, output / path.name)
    (output / "data").mkdir()
    for name in RUNTIME_DATA:
        shutil.copy2(root / "data" / name, output / "data" / name)
    return output


if __name__ == "__main__":
    print(f"Public artifact assembled: {build()}")
