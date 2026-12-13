"""Helpers for checking styles loaded directly or through generated CSS bundles."""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def loads_stylesheet(html: str, stylesheet: str, root: Path = ROOT) -> bool:
    """Check that the page links the stylesheet or a bundle containing its rules.

    Bundles preserve a source marker followed by the source CSS. A marker on
    its own is insufficient: it must be in a linked file with actual rules.
    """
    if stylesheet in html:
        return (root / stylesheet.lstrip('/')).is_file()
    for bundle in re.findall(r'["\'](/assets/bundles/[^"\']+\.css)["\']', html):
        path = root / bundle.lstrip('/')
        if not path.is_file():
            continue
        text = path.read_text(encoding='utf-8')
        marker = f'/* {stylesheet} */'
        if marker not in text:
            continue
        section = text.split(marker, 1)[1].split('/* /assets/', 1)[0]
        if '{' in section and '}' in section:
            return True
    return False
