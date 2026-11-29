"""Regenerates docs/LOVABLE_BUILD.md from docs/lovable_guide.template.md and lovable/src.
Run from the repo root: python scripts/build_lovable_guide.py"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def block(match: re.Match) -> str:
    rel = match.group(1)
    code = (ROOT / "lovable" / rel).read_text().rstrip()
    return f"Create the file `{rel}` with exactly this content:\n\n```tsx\n{code}\n```"


template = (ROOT / "docs" / "lovable_guide.template.md").read_text()
out = re.sub(r"\{\{file:([^}]+)\}\}", block, template)
(ROOT / "docs" / "LOVABLE_BUILD.md").write_text(out)
print("wrote docs/LOVABLE_BUILD.md")
